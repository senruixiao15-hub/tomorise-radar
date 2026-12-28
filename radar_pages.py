"""Four-page composition using the existing TomoRise dataset and edit workspace."""
from collections import Counter
from datetime import timedelta
import json
import pandas as pd
import streamlit as st
import radar_core as c
import radar_ui as u

class Dashboard:
    def __init__(self,data,history,current,lo,hi,month,label,legacy):
        self.data=data;self.history=history;self.ps=current;self.lo=lo;self.hi=hi;self.month=month;self.label=label;self.old=legacy
        self.brands=[b['name'] for b in data['brands'] if not st.session_state.get('radar_brands') or b['name'] in st.session_state.radar_brands]

    def scope(self,scope):return [p for p in self.ps if p['scope']==scope]
    def history_scope(self,scope):return [p for p in self.history if p['scope']==scope]
    def export(self,ps,key):
        st.download_button('导出 CSV',self.old['csv_bytes'](u.export_frame(ps)),file_name=f'tomorise-{key}-{self.label}.csv',mime='text/csv',key=key+'_csv')
    def editor(self,ps,key):
        self.old['post_detail'](ps,key)
    def updates(self,key):
        st.caption('数据观测截止 '+self.data['meta']['cutoff']+' · 每周一09:00（Asia/Shanghai）由本聊天定时核查、复核并发布。当前未连接全平台采集API。')
        if st.button('重新读取数据并生成报告',key=key+'_reload'):
            st.cache_data.clear();st.rerun()
        st.link_button('打开 Modash', 'https://marketer.modash.io/legacy-discovery/instagram')
        st.dataframe(pd.DataFrame(self.data['meta'].get('update_history',[])),hide_index=True,width='stretch')
        st.caption('重新读取只刷新已有数据，不代表完成新抓取；各条记录的采集时间不变。界面优化日期不冒充数据更新日期。')
        with st.expander('账号核验依据与数据缺口'):
            st.dataframe(pd.DataFrame([{k:a.get(k) for k in ['brand','platform','handle','url','market','level','observed_on','evidence']} for a in self.data['accounts']]),hide_index=True,width='stretch')
            st.write('A=官网直链；B=主页及品牌关联；C=候选，隔离展示。区域定位不等于真实受众分布；无明确官方关联的候选不纳入官号表现。')

    def overview(self):
        ss=self.scope('organic');ks=self.scope('kol');u.section('overview','metrics')
        metrics=[('监测品牌',len(self.brands)),('官号样本',len(ss)),('合作达人（含疑似）',len({(p['platform'],p['account']) for p in ks})),('合作帖（含疑似）',len(ks)),('官号累计播放',u.fmt(c.aggregate(ss)['views'])),('KOL累计播放',u.fmt(c.aggregate(ks)['views'])),('赞评互动数',u.fmt(c.aggregate(self.ps)['interactions'])),('数据观测截止',self.data['meta']['cutoff'])]
        for row in [metrics[:4],metrics[4:]]:
            for col,(name,value) in zip(st.columns(4),row):col.metric(name,value)
        st.caption(f'公开定向样本；全量覆盖未知。官号Views有效{c.aggregate(ss)["n_views"]}/{len(ss)}，KOL有效{c.aggregate(ks)["n_views"]}/{len(ks)}；合作帖含{sum(not p["confirmed"] for p in ks)}条疑似。播放为采集累计值，非本周期新增。')
        u.section('overview','findings');cases=c.pick_cases(self.ps,5)
        for p in cases:
            st.markdown(f'**{p["brand"]} · {p["topic"]}** — {p["highlight"]} [查看原帖]({p["url"]})')
        if not cases:st.caption('当前范围没有已收录案例，暂不生成核心发现。')
        elif len(cases)<3:st.caption('可引用案例不足3条，仅作个案观察。')
        u.section('overview','brands')
        for tab,name in zip(st.tabs(self.brands),self.brands):
            with tab:
                brand=next(b for b in self.data['brands'] if b['name']==name);st.caption(brand['position']+' · '+brand['points'])
                if brand.get('monitoring_note'):
                    st.markdown(f'[官网]({brand["site"]}) · [主体核验]({brand["identity_source"]})')
                    st.caption(brand['monitoring_note'])
                g=[p for p in self.ps if p['brand']==name];a=[p for p in g if p['scope']=='organic'];b=[p for p in g if p['scope']=='kol']
                st.markdown('**社媒营销重点**  '+(c.common(a,'topic') if a else '本期尚未收录'))
                st.markdown('**KOL营销重点**  '+(c.common(b,'creator_category')+'；内容涉及'+c.common(b,'topic') if b else '本期尚未发现可引用合作'))
                for p in c.pick_cases(g,2):st.markdown(f'**近期亮点** {p["highlight"]} [查看原帖]({p["url"]})')
        u.section('overview','feed');source=st.radio('动态来源',['全部','社媒官号','达人合作'],horizontal=True)
        feed=[p for p in self.ps if source=='全部' or p['source']==source];u.records(feed,'overview_feed',mode='feed');self.export(feed,'recent')
        u.section('overview','library');st.caption('按创意、家长痛点、教学价值与产品植入选取，保留真实封面与原帖；不要求都是高播放。')
        u.curated(self.ps,self.old['cards']);u.navigation('overview')

    def directory(self,ps):
        rows=[];candidates=[]
        for a in self.data['accounts']:
            if a['brand'] not in self.brands or st.session_state.radar_platform!='全部' and a['platform']!=st.session_state.radar_platform:continue
            if a['level'] not in ('A','B'):candidates.append(a);continue
            n=sum(p['brand']==a['brand'] and p['platform']==a['platform'] and p['account'].casefold()==str(a['handle']).casefold() for p in ps)
            rows.append([u.E(a['brand']),u.E(a['platform']),u.E('@'+a['handle']),u.link(a['url'],'查看账号'),u.E(a['followers_raw']),n,u.E(a['observed_on']),u.E(a['market'])])
        u.table(['品牌','平台','官方账号','主页链接','粉丝快照','收录帖数','最后核验','区域'],rows)
        st.caption('帖数0=本期台账未收录；不是实际零发布。账号与粉丝核验时间独立于帖子日期。')
        with st.expander('候选及未找到账号（不计入正式统计）'):
            st.dataframe(pd.DataFrame(candidates).drop(columns=['reason'],errors='ignore'),hide_index=True,width='stretch')

    def social(self):
        ps=self.scope('organic');history=self.history_scope('organic');u.section('social','reports');u.reports(ps,history,self.lo,self.hi,'social')
        u.section('social','brands');self.directory(ps)
        u.section('social','posts');ps=u.filters(ps,'social_posts_');u.records(ps,'social_posts');self.export(ps,'social_posts')
        with st.expander('保留内容卡片视图 / 人工编辑 / 收藏'):
            self.old['cards'](ps);self.editor(ps,'social_editor')
        u.section('social','performance');u.performance(ps)
        with st.expander('内容层级与TomoRise目标比例'):
            rows=[]
            for layer,target in [('上层',20),('中层',50),('下层',30)]:
                if ps:rows.append({'对象':'竞品样本','层级':layer,'占比':sum(p['layer']==layer for p in ps)/len(ps)*100})
                rows.append({'对象':'TomoRise目标','层级':layer,'占比':target})
            import altair as alt
            st.altair_chart(alt.Chart(pd.DataFrame(rows)).mark_bar().encode(y='对象:N',x=alt.X('占比:Q',stack='zero',scale=alt.Scale(domain=[0,100])),color=alt.Color('层级:N',scale=alt.Scale(domain=['上层','中层','下层'],range=['#c2d59c','#49795d','#d8ae78'])),tooltip=['对象','层级',alt.Tooltip('占比:Q',format='.1f')]).properties(height=170),width='stretch')
            st.caption(f'样本n={len(ps)}；依据配文归类。免费试听CTA不自动决定主层级。')
        u.section('social','views');u.records(c.ranked(ps,'views',10),'social_views',ranked=True)
        u.section('social','engagement');metric=st.radio('高互动榜指标',['互动数','评论量','互动率'],horizontal=True,key='social_rank_metric')
        field={'互动数':'interactions','评论量':'comments','互动率':'er_views'}[metric];u.records(c.ranked(ps,field,10),'social_engagement',ranked=True)
        with st.expander('相对爆款指数 / 发布时间分布'):
            st.caption('相对爆款指数N/A：同账号同平台近90天同类视频基线不足。')
            if ps:st.bar_chart(pd.DataFrame({'日期':[p['date'] for p in ps]}).groupby('日期').size().rename('已收录条数'))
        u.section('social','updates');self.updates('social');u.navigation('social')

    def kol(self):
        ps=self.scope('kol');history=self.history_scope('kol');u.section('kol','reports');u.reports(ps,history,self.lo,self.hi,'kol')
        u.section('kol','changes')
        options=c.weeks(self.lo,self.hi);i=c.default_week(ps,options)
        recent=c.within(ps,options[i][1],options[i][2]) if options else []
        st.caption('最新有数据的自然周：'+options[i][0] if options else '无有效自然周')
        for p in c.pick_cases(recent,3):st.markdown(f'**{p["brand"]} · @{p["account"]}**：{p["highlight"]} [查看原帖]({p["url"]})')
        if not recent:st.caption('本月尚未收录合作；不能据此判断品牌没有合作。')
        u.section('kol','strategy');u.kol_strategy(ps,self.brands)
        u.section('kol','posts');ps=u.filters(ps,'kol_posts_')
        cols=st.columns(3);cols[0].metric('收录达人（去重）',len({(p['platform'],p['account']) for p in ps}));cols[1].metric('确认 / 疑似帖',f'{sum(p["confirmed"] for p in ps)} / {sum(not p["confirmed"] for p in ps)}');cols[2].metric('累计播放（含疑似）',u.fmt(c.aggregate(ps)['views']))
        u.records(ps,'kol_posts',mode='kol');self.export(ps,'kol_posts')
        with st.expander('达人资源库 / 受众资料'):
            for key in dict.fromkeys(p['creator'] for p in ps):
                p=next(p for p in ps if p['creator']==key);profile=p['creator_profile']
                st.markdown(f'**{profile["name"]}** · [查看账号]({profile["url"]}) · {u.fmt(profile.get("followers"))} · {p["creator_category"]}')
                st.write(profile['fit']);st.caption(f'国家/地区：{profile.get("location","待核验")}；美国受众：{u.fmt(profile.get("audience_us"),True)}；年龄/性别：{profile.get("audience_demographics","待核验")}')
        u.section('kol','scale');history=c.filter_posts(history,category=st.session_state.get('kol_posts_category','全部'),layer=st.session_state.get('kol_posts_layer','全部'),kind=st.session_state.get('kol_posts_format','全部'));u.scale(history,self.brands,self.month)
        u.section('kol','ranking');metric=st.radio('KOL榜单指标',['播放量','互动数','ER by Views','View Rate','相对爆款指数'],horizontal=True)
        if metric=='相对爆款指数':st.caption('N/A：缺少达人同平台近90天日常同类视频基线。')
        else:u.records(c.ranked(ps,{'播放量':'views','互动数':'interactions','ER by Views':'er_views','View Rate':'view_rate'}[metric],20),'kol_ranking',mode='kol',ranked=True)
        u.section('kol','editor');self.editor(ps,'kol_editor')
        u.section('kol','updates');self.updates('kol')
        with st.expander('Modash年度回溯 / Story缺失记录'):
            st.write(self.data.get('annual_audit',{}));st.dataframe(pd.DataFrame(self.data.get('kol_unavailable',[])),hide_index=True,width='stretch')
        with st.expander('Modash独立发现池（无竞品合作证据）'):
            st.caption('独立候选不计入合作人数。此处按本期观测日期筛选，非合作发布日期。')
            cs=[x for x in self.data['modash'] if self.lo.isoformat()<=x['observed_on']<=self.hi.isoformat() and (st.session_state.radar_platform=='全部' or x['platform']==st.session_state.radar_platform)]
            frame=pd.DataFrame([{k:x.get(k) for k in ['name','id','platform','followers','avg_views','er','fake','us','url','observed_on']} for x in cs]);st.dataframe(frame,hide_index=True,width='stretch',column_config={'url':st.column_config.LinkColumn(display_text='查看账号')})
            if len(frame):st.download_button('导出Modash候选CSV',self.old['csv_bytes'](frame),file_name='modash-candidates.csv')
            st.caption('供应商ER=近两月单帖点赞中位数/粉丝；不与本看板赞评互动率混用。')
        u.navigation('kol')

    def insights(self):
        ks=self.scope('kol');ss=self.scope('organic');u.section('insights','top')
        metric=st.radio('TOP 5排序',['播放量','互动数','互动率'],horizontal=True);field={'播放量':'views','互动数':'interactions','互动率':'er_views'}[metric]
        leaders=c.ranked(ks,field,5);u.records(leaders,'insight_top',mode='kol',ranked=True)
        for p in c.pick_cases(leaders,2):st.markdown(f'**Learning** {p["learning"]} [案例]({p["url"]})')
        u.section('insights','creators');recommendations=[]
        for creator in dict.fromkeys(p['creator'] for p in ks):
            g=[p for p in ks if p['creator']==creator];p=c.pick_cases(g,1)[0];profile=p['creator_profile'];us=profile.get('audience_us');fake=profile.get('fake')
            caution=(us is not None and us<50) or (fake is not None and fake>30)
            if caution:continue
            recommendations.append([u.E(profile['name']),u.link(profile['url'],'查看账号'),u.E(p['creator_category']),u.fmt(p.get('followers')),u.E(p['idea']),u.E(profile['fit']),u.link(p['url'])])
        u.table(['达人','账号链接','达人类型','粉丝量','关注方向','推荐原因及待核验','参考视频'],recommendations[:5])
        st.caption(f'当前月份只有{min(5,len(recommendations))}位具备可引用内容且未触发已知受众质量疑点的研究对象，不凑3–5位。研究关注不等于合作推荐；高中SAT案例须先核验低年级家庭匹配。')
        excluded=[p for p in ks if (p.get('creator_profile',{}).get('fake') or 0)>30]
        if excluded:
            with st.expander('暂不优先推荐的达人及原因'):
                for creator in dict.fromkeys(p['creator'] for p in excluded):
                    p=next(p for p in excluded if p['creator']==creator);st.write(p['creator_profile']['fit']);st.markdown(f'[查看账号]({p["creator_profile"]["url"]}) · [查看参考原帖]({p["url"]})')
        u.section('insights','social');cases=c.pick_cases(ss,5)
        u.table(['核心洞察','参考品牌','内容案例','为什么值得关注','原帖链接'],[[u.E(p['learning']),u.E(p['brand']),u.E(p['title']),u.E(p['highlight']),u.link(p['url'])] for p in cases])
        if 0<len(cases)<3:st.caption('有效案例不足3类，仅展示有依据的观察。')
        u.section('insights','tests');st.caption('TomoRise正在承接广告流量：优先解释真人导师、一对一Math/ELA的价值与试听过程。社媒目标20%上层/50%中层/30%下层，为自身规划，不是竞品分布。每月12条可先按2/6/4执行，下月轮换3/6/3。')
        actions=[]
        for scope,label in [('organic','社媒'),('kol','KOL')]:
            group=[p for p in self.ps if p['scope']==scope]
            for p in c.pick_cases(group,4):actions.append((label,p))
        u.table(['营销类型 / 内容层级','可测方向','为什么值得测试','竞品参考及链接','TomoRise可以怎么做'],[[label+' / '+u.E(p['suggested_layer']),u.E(p['idea']),u.E(p['learning']),u.E(p['brand'])+' '+u.link(p['url']),u.E(p['action'])] for label,p in actions])
        st.caption('Common Core对齐、试听FAQ和真实课堂可作后续素材方向；没有竞品原帖支持的主张不作为竞品结论。高播放和互动不能替代实际预约、到课与付费数据。')
        with st.expander('保留行动状态、测试结果与历史洞察'):
            for label,p in actions:
                key='test:'+p['key'];current=st.session_state.radar_actions.get(key,{})
                with st.form(key):
                    st.markdown('**'+p['idea']+'**');status=st.selectbox('状态',['待执行','测试中','已验证','暂缓'],index=['待执行','测试中','已验证','暂缓'].index(current.get('status','待执行')))
                    note=st.text_area('实际测试数据 / 后续Learning',current.get('note',''))
                    if st.form_submit_button('保存会话记录'):st.session_state.radar_actions[key]={'status':status,'note':note};st.rerun()
            st.caption('旧版行动ID与结果保留在备份中；当前工作区可导出并恢复。')
            st.json(st.session_state.radar_actions,expanded=False)
            archive_path=self.old['root']/'report_archive.json'
            archives=json.loads(archive_path.read_text()) if archive_path.exists() else {}
            report_dir=self.old['root']/'reports'
            if report_dir.exists():archives.update({p.name:p.read_text() for p in report_dir.glob('*.md')})
            for name,text in sorted(archives.items()):
                st.download_button('历史报告：'+name,text.encode(),file_name=name,key='history_'+name)
        report={'period':self.label,'cutoff':self.data['meta']['cutoff'],'sample':len(self.ps),'source_posts':[p['url'] for p in self.ps],
                'kol_top5':[{'brand':p['brand'],'creator':p['account'],'views':p.get('views'),'interactions':p['interactions'],'er_views':p['er_views'],'summary':p['summary'],'highlight':p['highlight'],'url':p['url']} for p in leaders],
                'creators_to_research':[{'creator':row[0],'profile_and_reference':row[1:]} for row in recommendations[:5]],
                'social_learnings':[{'brand':p['brand'],'finding':p['learning'],'evidence':p['url'],'action':p['action']} for p in cases],
                'test_directions':[{'module':label,'layer':p['suggested_layer'],'idea':p['idea'],'why':p['learning'],'evidence':p['url'],'action':p['action'],'test_record':st.session_state.radar_actions.get('test:'+p['key'],{})} for label,p in actions],
                'limitations':'Caption-only；部分样本，覆盖率未知；研究对象不等于合作推荐；效果仍需测试。'}
        st.download_button('导出本期完整洞察',json.dumps(report,ensure_ascii=False,indent=2).encode(),file_name=f'insights-{self.label}.json')
        u.navigation('insights')
