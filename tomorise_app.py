"""Tomorise Radar: native Streamlit dashboard, evidence-led public data."""
from __future__ import annotations
import base64
import copy
import csv
import html
import io
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import mean, median
from zoneinfo import ZoneInfo
import altair as alt
import pandas as pd
import streamlit as st
import radar_core as core
import radar_ui as ui
from radar_pages import Dashboard

ROOT = Path(__file__).resolve().parent
TZ = ZoneInfo('Asia/Shanghai')
st.set_page_config(page_title='Tomorise Radar | 竞品监测', page_icon='🌱', layout='wide')

@st.cache_data(ttl=60)
def load_data(version):
    return json.loads((ROOT / 'data.json').read_text(encoding='utf-8'))

DATA = load_data((ROOT / 'data.json').stat().st_mtime_ns)
CUTOFF = date.fromisoformat(DATA['meta']['cutoff'])
if 'radar_edits' not in st.session_state:
    st.session_state.radar_edits = {}
    st.session_state.radar_favorites = []
    st.session_state.radar_actions = {}

st.markdown('''<style>
[data-testid="stSidebar"]{background:#173c2f;color:#dce8df}
[data-testid="stSidebar"] *{color:inherit}
[data-testid="stSidebar"] [data-baseweb="select"] *{color:#23342f}
[data-testid="stMetric"]{background:#fff;padding:17px;border:1px solid #e3e8e2;border-radius:10px}
[data-testid="stMetricLabel"]{color:#79867f;font-size:12px}
[data-testid="stMetricValue"]{font-size:30px}
.block-container{padding-top:2rem;max-width:1550px}
h1{letter-spacing:-.6px;font-size:30px!important}
h2{font-size:21px!important}h3{font-size:17px!important}
.stCaption{color:#79867f}
</style>''', unsafe_allow_html=True)


def integer(v):
    return 'N/A' if v is None or pd.isna(v) else f'{v:,.0f}'


def percent(v):
    return 'N/A' if v is None or pd.isna(v) else f'{v:.2f}%'


def er(p, denominator='views'):
    d=p.get(denominator)
    return (p['likes']+p['comments'])/d*100 if p.get('likes') is not None and p.get('comments') is not None and d is not None and d>0 else None


def tier(v):
    if v is None: return 'N/A'
    return '未达Nano' if v<1000 else 'Nano' if v<10000 else 'Micro' if v<50000 else 'Mid-tier' if v<100000 else 'Macro' if v<1000000 else 'Mega'


def post_date(p):
    if p.get('published_precision')=='day':return date.fromisoformat(p['published_at'][:10])
    return datetime.fromisoformat(p['published_at'].replace('Z','+00:00')).astimezone(TZ).date()


def raw_records():
    return [{**p, **st.session_state.radar_edits.get(p['id'], {})} for p in DATA['posts']]


def matches(p, dates=True):
    q=query.casefold()
    observed=p.get('observed_on')
    d=post_date(p) if p.get('published_at') else date.fromisoformat(observed) if observed else None
    return (not brands or p.get('brand') in brands) and (platform=='全部' or p.get('platform')==platform) and (not dates or d is not None and start<=d<=end) and (not q or q in json.dumps(p,ensure_ascii=False).casefold())


def selected(scope=None):
    return [p for p in raw_records() if matches(p) and (scope is None or p['scope']==scope)]


def context():
    st.caption(f'统计周期 {start}—{end} · Asia/Shanghai · 数据观测截止 {CUTOFF} · 共{len(selected())}条符合筛选的真实原帖')
    st.info('公开页面定向抽样；不是90/365天全量。播放/粉丝为采集时累计值，无法区分自然与付费流量。N/A表示未取得或不适用。', icon='ℹ️')


def coverage(ps):
    videos=[p for p in ps if p['format']!='图文']
    st.caption(f"样本 n={len(ps)} ｜ 视频Views有效 {sum(p.get('views') is not None for p in videos)}/{len(videos)} ｜ 点赞有效 {sum(p.get('likes') is not None for p in ps)}/{len(ps)} ｜ ER-V有效 {sum(er(p) is not None for p in videos)}/{len(videos)} ｜ 全量覆盖率：未知")


def overview_metrics(ps, collabs):
    video=[p for p in ps if p['format']!='图文']; values=[p['views'] for p in video if p['views'] is not None]; ers=[er(p) for p in ps if er(p) is not None]
    cols=st.columns(4)
    cols[0].metric('官号内容样本',len(ps));cols[0].caption('去重原帖；不含商业Collab')
    cols[1].metric('样本累计播放',integer(sum(values)) if values else 'N/A');cols[1].caption(f'有效{len(values)}/{len(video)}条视频；非周期新增')
    cols[2].metric('平均 ER by Views',percent(mean(ers)) if ers else 'N/A');cols[2].caption(f'Likes + Comments；n={len(ers)}')
    confirmed=[p for p in collabs if p['collaboration']=='已确认商业合作']
    cols[3].metric('已确认商业合作达人',len({p['creator'] for p in confirmed}));cols[3].caption(f'{len(confirmed)}条已披露合作；另有{len(collabs)-len(confirmed)}条疑似；非全量')


def metric_frame(ps):
    rows=[]
    for p in ps:
        rows.append({'品牌':p['brand'],'平台':p['platform'],'发布日期':str(post_date(p)),'达人 / 账号':p['account'],'标题':p['title'],'视频内容简介':p['summary'],'层级':p['layer'],'分类':p['category'],'形式':p['format'],'播放量':p['views'],'播放为约数':p.get('views_approx',False),'点赞':p['likes'],'评论':p['comments'],'分享':p['shares'],'ER by Views %':er(p),'ER by Followers %':er(p,'followers'),'采集时粉丝':p['followers'],'粉丝为约数':p.get('followers_approx',False),'CTA':p.get('cta'),'CTA类型':p['cta_type'],'合作性质':p['collaboration'],'合作证据':p['evidence'],'原帖':p['url'],'分析输入':'Caption','采集时间':p['observed_on'],'指标来源说明':p.get('metrics_note','Instagram公开页面采集')})
    return pd.DataFrame(rows)


def csv_bytes(frame):
    def escape(v):
        if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')):return "'"+v
        return v
    return frame.map(escape).to_csv(index=False,na_rep='N/A').encode('utf-8-sig')


def post_table(ps,key):
    frame=metric_frame(ps)
    if frame.empty:st.warning('当前筛选没有帖子样本；请调整品牌、平台或时间。');return
    columns=['品牌','发布日期','标题','视频内容简介','层级','播放量','点赞','评论','ER by Views %','原帖']
    if any(p['scope']=='kol' for p in ps):columns=['品牌','达人 / 账号','发布日期','标题','视频内容简介','合作性质','播放量','点赞','评论','ER by Views %','原帖']
    view=frame[columns]
    st.dataframe(view,hide_index=True,width='stretch',row_height=110,column_config={'视频内容简介':st.column_config.TextColumn(width='large',help='中文简介，当前仅Caption初判；双击单元格可查看完整文字'),'原帖':st.column_config.LinkColumn('原帖',display_text='打开 ↗'),'ER by Views %':st.column_config.NumberColumn(format='%.2f%%'),'播放量':st.column_config.NumberColumn(format='localized')})
    st.download_button('↓ 导出当前逐帖CSV',csv_bytes(frame),file_name=f'tomorise-{key}-{CUTOFF}.csv',mime='text/csv',key='csv_'+key)
    coverage(ps)


def show_image(p):
    src=p.get('thumbnail')
    if src and src.startswith('data:image/'):
        st.image(base64.b64decode(src.split(',',1)[1]),width='stretch')
    elif src and (ROOT/src).is_file():st.image(str(ROOT/src),width='stretch')
    else:st.caption('封面N/A')


def cards(ps,limit=None):
    if not ps:st.warning('当前筛选没有内容样本。');return
    for i,p in enumerate(ps[:limit] if limit else ps):
        if i%3==0:cols=st.columns(3)
        with cols[i%3],st.container(border=True):
            show_image(p)
            st.caption(f"{p['brand']} · {post_date(p)} · {p['format']}")
            st.markdown(f"**{html.escape(p['title'])}**")
            st.write(p['summary'])
            st.caption(f"播放 {'≈ ' if p.get('views_approx') else ''}{integer(p['views'])} ｜ {p['layer']} ｜ ER-V {percent(er(p))}")
            st.link_button('查看原帖',p['url'],width='stretch')


def post_detail(ps,key):
    if not ps:return
    p=st.selectbox('选择内容查看原文、证据与修正',ps,format_func=lambda p:f"{p['brand']} / {p['title']}",key=key+'_select')
    with st.expander('原文与分析依据',expanded=False):
        st.write(p['summary']);st.caption(f"@{p['account']} · UTC {p['published_at']} · 采集 {p['observed_on']}")
        if p.get('published_evidence_note'):st.warning(p['published_evidence_note'])
        st.markdown('**Original Caption**');st.text(p['caption'])
        st.markdown('**文案吸引点（非已验证视频前3秒）**');st.write(p['caption'].split('\n')[0])
        st.markdown('**CTA**');st.write(p.get('cta') or '无明确CTA')
        st.markdown('**合作/来源证据**');st.write(p['evidence'])
        st.caption(p['analysis_status'])
        if p.get('metrics_note'):st.caption(p['metrics_note'])
        st.caption(f"ER-V={percent(er(p))}；ER-F={percent(er(p,'followers'))}。统一分子Likes+Comments，不含Shares。Followers={integer(p['followers'])}，于{p['followers_observed_on']}采集，并非发布时粉丝；舍入分母得到约值。")
        marked=p['id'] in st.session_state.radar_favorites
        if st.button('★ 取消收藏' if marked else '☆ 收藏内容',key=key+'_fav'):
            if marked:st.session_state.radar_favorites.remove(p['id'])
            else:st.session_state.radar_favorites.append(p['id'])
            st.rerun()
    with st.expander('人工修正 · 当前会话，可下载备份'):
        with st.form(key+'_edit'):
            layer=st.selectbox('主要内容层级',['上层','中层','下层'],index=['上层','中层','下层'].index(p['layer']))
            summary=st.text_area('中文简介',p['summary'])
            note=st.text_area('修正依据 / 人工备注',p.get('note',''))
            if st.form_submit_button('保存会话修正'):
                st.session_state.radar_edits[p['id']]={'layer':layer,'summary':summary,'note':note,'edited_at':datetime.now(TZ).isoformat()};st.rerun()
        st.caption('源数据由GitHub版本持久保存；会话修正与收藏请下载备份，不依赖Streamlit临时磁盘。')


def overview_page():
    st.title('竞品总览');context();organic=selected('organic');collabs=selected('kol');overview_metrics(organic,collabs)
    st.subheader('竞品账号与产品定位')
    bs=[b for b in DATA['brands'] if not brands or b['name'] in brands]
    cols=st.columns(max(len(bs),1))
    for c,b in zip(cols,bs):
        with c,st.container(border=True):
            st.markdown('**'+b['name']+(' · 核心对标' if b['name']=='Brighterly' else '')+'**');st.caption(b['position']);st.write(b['points'])
            aa=[a for a in DATA['accounts'] if a['brand']==b['name'] and matches(a)]
            ig=next((a for a in aa if a['handle']=='cuemath_usa'),next((a for a in aa if a['platform']=='Instagram'),None))
            if ig:st.metric('Instagram 美国' if ig['handle']=='cuemath_usa' else 'Instagram',ig['followers_raw'])
            for a in aa:
                if a['url']:st.markdown(f"[{a['platform']} · @{a['handle']}]({a['url']}) · {a['level']}")
            st.link_button('官网',b['site']);st.caption('粉丝为观测快照，全球与美国账号分开。')
    left,right=st.columns(2)
    with left,st.container(border=True):
        st.subheader('已收录官号样本数量')
        count=pd.DataFrame({'品牌':[b['name'] for b in bs],'条数':[sum(p['brand']==b['name'] for p in organic) for b in bs]})
        chart=alt.Chart(count).mark_bar(color='#49795d',cornerRadiusEnd=4).encode(y=alt.Y('品牌:N',sort=None),x=alt.X('条数:Q',axis=alt.Axis(tickMinStep=1)),tooltip=['品牌','条数']).properties(height=220)
        st.altair_chart(chart,width='stretch');st.caption('定向样本数量，不是实际发布总量；0表示本周期未收录。')
    with right,st.container(border=True):
        st.subheader('内容层级 × Tomorise目标')
        n=len(organic);values=[]
        for level,target in [('上层',20),('中层',50),('下层',30)]:
            if n:values.append({'对象':'竞品样本','层级':level,'占比':sum(p['layer']==level for p in organic)/n*100})
            values.append({'对象':'Tomorise目标','层级':level,'占比':target})
        chart=alt.Chart(pd.DataFrame(values)).mark_bar().encode(y=alt.Y('对象:N',title=None),x=alt.X('占比:Q',stack='zero',scale=alt.Scale(domain=[0,100])),color=alt.Color('层级:N',scale=alt.Scale(domain=['上层','中层','下层'],range=['#c2d59c','#49795d','#d8ae78'])),tooltip=['对象','层级',alt.Tooltip('占比:Q',format='.1f')]).properties(height=210)
        st.altair_chart(chart,width='stretch');st.caption(f'n={n}；Caption初判。包含免费试听CTA不自动归入下层。')
    st.subheader('值得打开的真实内容');cards(sorted(selected(),key=lambda p:p['views'] or -1,reverse=True),limit=3)


def report_markdown(scope,lo,hi,label):
    ps=[p for p in raw_records() if p['scope']==scope and matches(p,dates=False) and lo<=post_date(p)<=hi]
    title='社媒' if scope=='organic' else 'KOL'
    lines=[f'## {title}{label}总结',f'周期：{lo}—{hi} · 数据观测截止 {CUTOFF} · 样本 n={len(ps)}',
        '范围：沿用品牌、平台、关键词筛选；报告周期独立于下方逐帖时间筛选。公开定向抽样，完整覆盖率未知；累计指标不是本周期新增。']
    if not ps:return '\n\n'.join(lines+['本周期尚无已收录内容，不能认定竞品没有发布或合作。暂无足够证据生成策略变化结论。'])
    vals=[p['views'] for p in ps if p.get('views') is not None];ers=[er(p) for p in ps if er(p) is not None]
    lines.append(f'**表现概览**：收录{len(ps)}条；有效播放样本{len(vals)}/{len(ps)}，累计播放约{integer(sum(vals)) if vals else "N/A"}；平均ER-V {percent(mean(ers)) if ers else "N/A"}（n={len(ers)}，Likes+Comments）。')
    if scope=='kol':
        n=sum(p['collaboration']=='已确认商业合作' for p in ps)
        lines.append(f'**合作规模**：{len({p["creator"] for p in ps})}位达人；{n}条原帖确认商业合作，{len(ps)-n}条疑似。新增/重复合作人数因完整历史不足为N/A。')
    count=lambda key:'；'.join(f'{k} {sum(p[key]==k for p in ps)}条' for k in sorted({p[key] for p in ps}))
    lines.append('**竞品与内容方向**：'+count('brand')+'。分类：'+count('category')+'。层级：'+count('layer')+'。')
    lines.append('**CTA观察**：'+count('cta_type')+'。CTA存在不等于实际带来转化。')
    lines.append('**代表内容及具体简介**')
    for p in sorted(ps,key=lambda p:p.get('views') or -1,reverse=True)[:3]:
        lines.append(f'- [{p["brand"]} · {p["title"]}]({p["url"]})：约{integer(p["views"])}播放，ER-V {percent(er(p))}。{p["summary"]}')
    available={p['id'] for p in ps}
    relevant=[x for x in LEARNINGS if set(x[2])<=available]
    lines.append('**Learning与下周期行动（待验证）**')
    if relevant:
        for x in relevant:lines.append(f'- {x[1]}：{x[6]} 行动：{x[7]} KPI：{x[8]}。依据为上述原帖，效果解释可信度低。')
    else:
        p=max(ps,key=lambda p:p.get('views') or -1)
        lines.append(f'- 可把“{p["title"]}”作为单条脚本参考，先测试1条对应Grades 1–9的内容，使用独立追踪链接，记录有效评论和试听开始数。样本不能证明该类型普遍最佳。')
    lines.append('**变化与限制**：历史未完整回填，环比增长、全量发布频次、新Campaign/新达人判定为N/A；当前只能描述已收录动作。仅Caption分析；供应商与平台采集时间、舍入口径可能不同。')
    return '\n\n'.join(lines)


def report_header(scope):
    st.subheader('周报与月报 · 本周期重点')
    week=CUTOFF-timedelta(days=CUTOFF.weekday());month=CUTOFF.replace(day=1)
    previous_month_end=month-timedelta(days=1)
    choices={'本周（截至快照）':(week,CUTOFF,'周报'),'上周（完整自然周）':(week-timedelta(days=7),week-timedelta(days=1),'周报'),'本月（截至快照）':(month,CUTOFF,'月报'),'上月（完整自然月）':(previous_month_end.replace(day=1),previous_month_end,'月报')}
    left,right=st.columns(2)
    for col,options,key in [(left,list(choices)[:2],'weekly'),(right,list(choices)[2:],'monthly')]:
        with col,st.container(border=True):
            choice=st.selectbox('报告周期',options,key=f'{scope}_{key}')
            lo,hi,label=choices[choice];report=report_markdown(scope,lo,hi,label)
            st.markdown(report)
            st.download_button('↓ 导出'+label,report.encode(),file_name=f'tomorise-{scope}-{key}-{lo}-{hi}.md',mime='text/markdown',key=f'{scope}_{key}_download')
    st.divider()


def social_page():
    st.title('Social Media · 社媒监测');report_header('organic');context();ps=selected('organic')
    a,b,c,d=st.tabs(['内容卡片','逐帖记录','播放榜','发布时间分布'])
    with a:cards(sorted(ps,key=lambda p:p['views'] or -1,reverse=True));coverage(ps)
    with b:post_table(ps,'social');post_detail(ps,'social')
    with c:
        by=st.selectbox('榜单指标',['播放量','ER by Views','点赞量','相对爆款指数'])
        if by=='相对爆款指数':st.warning('N/A：同账号、同平台、同类型近90天对照样本不足；不能用跨品牌样本中位数替代。')
        else:
            value=lambda p:p['views'] if by=='播放量' else p['likes'] if by=='点赞量' else er(p)
            ranked=sorted([p for p in ps if value(p) is not None],key=value,reverse=True)[:10];post_table(ranked,'ranking')
    with d:
        if ps:
            dates=pd.DataFrame({'发布日期':[post_date(p) for p in ps]});counts=dates.groupby('发布日期').size().reset_index(name='已收录条数')
            st.altair_chart(alt.Chart(counts).mark_bar(color='#49795d').encode(x='发布日期:T',y=alt.Y('已收录条数:Q',axis=alt.Axis(tickMinStep=1)),tooltip=['发布日期:T','已收录条数']),width='stretch')
        else:st.info('没有日期样本。')
        st.caption('展示已收录样本的日期分布。未收录的日期不是0发布；历史未全量回填。')


def kol_page():
    st.title('KOL · 达人合作');report_header('kol');context()
    annual=st.toggle('逐帖查看近一年',value=True,help='默认2025-12-17—2026-12-16，保留品牌、平台及关键词筛选；关闭后使用侧栏日期。')
    ps=[p for p in raw_records() if p['scope']=='kol' and matches(p,dates=False) and CUTOFF-timedelta(days=364)<=post_date(p)<=CUTOFF] if annual else selected('kol')
    if annual:st.caption(f'KOL逐帖有效周期：{CUTOFF-timedelta(days=364)}—{CUTOFF}；年度回溯进行中，非全量。')
    a,b,c,d=st.tabs(['合作记录与资源库','Modash公开发现','月度已发现规模','Modash年度回溯'])
    with a:
        cols=st.columns(3);cols[0].metric('已发现合作达人（含疑似）',len({p['creator'] for p in ps}));cols[1].metric('确认 / 疑似合作帖',f'{sum(p["collaboration"]=="已确认商业合作" for p in ps)} / {sum(p["collaboration"]!="已确认商业合作" for p in ps)}');cols[2].metric('样本累计播放（含疑似）','≈ '+integer(sum(p['views'] for p in ps if p['views'] is not None)) if ps else 'N/A')
        post_table(ps,'kol');post_detail(ps,'kol')
        for creator in DATA['creators']:
            cp=[p for p in ps if p['creator']==creator['id']]
            if not cp:continue
            with st.container(border=True):
                st.subheader(creator['name']);st.markdown(f"[@{creator['handle']}]({creator['url']})")
                st.write(f"{creator['followers_raw']}粉丝（约值） · {tier(creator['followers'])} · {creator['category']}")
                st.write(creator['fit']);st.caption('档案来源：'+creator['source'])
                if creator.get('location'):st.caption('地区：'+creator['location'])
                st.caption('没有披露的费用、Leads、CPA、ROI均为N/A；粉丝为当前档案快照，非发帖时粉丝。')
    with b:
        st.info('独立候选池：没有竞品合作证据，不进入合作总量。品牌筛选不用于此通用发现池；按平台、关键词和画像观测日期筛选。')
        cs=[c for c in DATA['modash'] if (platform=='全部' or c['platform']==platform) and start<=date.fromisoformat(c['observed_on'])<=end and (not query or query.casefold() in json.dumps(c,ensure_ascii=False).casefold())]
        frame=pd.DataFrame([{'达人':c['name'],'Handle':c['id'],'国家':c['country'],'Followers':c['followers'],'等级':tier(c['followers']),'供应商ER %':c['er'],'平均Reel播放':c['avg_views'],'Fake Followers估计 %':c['fake'],'美国受众 %':c['us'],'主页':c['url']} for c in cs])
        st.dataframe(frame,hide_index=True,width='stretch',column_config={'主页':st.column_config.LinkColumn(display_text='打开 ↗')})
        if not frame.empty:st.download_button('↓ 导出Modash发现池CSV',csv_bytes(frame),file_name='tomorise-modash-public.csv')
        st.caption('Modash公开目录更新2026-12-15。ER=近两个月每帖点赞中位数/粉丝量，不与逐帖ER混算。锁定/模糊受众数据不读取；Fake Followers为供应商估计。')
        st.link_button('查看Modash公开原始目录','https://www.modash.io/find-influencers/parenting/female')
    with c:
        monthly={}
        for p in ps:monthly.setdefault((str(post_date(p))[:7],p['brand']),[]).append(p)
        st.dataframe(pd.DataFrame([{'月份':m,'品牌':b,'去重达人':len({p['creator'] for p in ss}),'合作帖数':len(ss),'播放量约值':sum(p['views'] for p in ss if p['views'] is not None),'新增/重复':'N/A：历史不足'} for (m,b),ss in monthly.items()]),hide_index=True,width='stretch')
        st.caption('只展示监测期已发现规模；未知月份不填0，不把首次发现当作品牌历史首次合作。')
    with d:
        audit=DATA.get('annual_audit',{})
        st.write(f'目标回溯：{audit.get("start","N/A")}—{audit.get("end","N/A")} · {audit.get("status","未开始")}')
        st.caption(audit.get('source',''))
        st.info('Discovery历史提及/合作品牌匹配不是近一年合作总量；逐位进入Last 12 months后再核验原帖。未确认候选不进入正式合作统计。')
        st.dataframe(pd.DataFrame(audit.get('queries',[])),hide_index=True,width='stretch')
        st.caption('Brand mentions查询：'+audit.get('brand_mentions','N/A'))
        st.subheader('无法回溯完整数据的Story')
        st.dataframe(pd.DataFrame(DATA.get('kol_unavailable',[])),hide_index=True,width='stretch',column_config={'source_url':st.column_config.LinkColumn(display_text='Modash依据 ↗')})
        st.link_button('打开Modash历史合作检索','https://marketer.modash.io/legacy-discovery/instagram')


LEARNINGS=[
    ('reading','Brighterly',['DgyOdQfIgfv'],'把阅读分级困惑变成信任栏目','用“家长12个标签页”场景解释Lexile、GRL、DRA、AR。','术语翻译可能降低理解门槛；尚不能证明需求普遍或转化更高。','ELA可从家长能识别的阅读困惑开始。','测试1条“读得流利≠读懂”的专家讲解，评论收集疑问。','收藏率、有效提问、资料领取/试听点击','P1'),
    ('keyword','Cuemath',['Dg-hBo8ofY4','Dg76fk3N8XG'],'评论领指南与免费测评是不同承接','美国账号分别用Comment MATHFIT领指南、免费MathFit Evaluation。','不同门槛可能匹配不同信任阶段；缺少真实线索和转化数据。','谜题带测评CTA仍可归上层，以主体内容目标判定。','同主题测试“评论领清单”与“免费测评”，使用独立追踪链接。','关键词评论、测评开始/完成率','P1'),
    ('challenge','eTutorWorld',['Dg5auPlFW9P','Dg0FshZkVyA'],'先答题再揭晓，促销保持次要','几何题、运算顺序题先引导作答，再附试听。','明确问题可能更便于互动；发布时长与样本量不同，不作因果判断。','把SAT题降阶为Grades 1–9数学挑战，不照搬考试定位。','测试2条不同年级的20秒数学挑战。','作答评论/千次播放、收藏、试听点击','P1'),
    ('creator','Varsity Tutors',['DgxqHxMJPDJ','DgsQireNH6x'],'Micro与Mid-tier妈妈达人都出现商业合作','公开合作的主页粉丝约1.2万和6.4万，均以家长不擅长SAT辅导为切入点。','家长角色可能让植入顺畅；两条不能代表品牌总预算和等级偏好。','借鉴“家长边界→专业支持”的叙事，转为目标低年级。','筛5位低年级妈妈达人，核验北美受众与真实课堂素材能力。','5份合格档案、追踪链接点击、合格试听预约','P0')]


def current_insights():
    ids={p['id'] for p in selected()}
    return [i for i in LEARNINGS if set(i[2])<=ids]


def insight_markdown():
    text=f'# Tomorise 综合洞察\n\n周期：{start}—{end}；快照：{CUTOFF}；品牌：{brands or "全部"}；平台：{platform}；关键词：{query or "无"}；n={len(selected())}。公开定向样本；非全量；仅Caption分析。\n'
    lookup={p['id']:p for p in selected()}
    for id,brand,ids,title,finding,why,learning,action,kpi,priority in current_insights():
        text+=f'\n## {title}\n\nFinding：{finding}\n\nEvidence（n={len(ids)}）：\n'
        text+='\n'.join(f"- {lookup[x]['title']}：{'约' if lookup[x].get('views_approx') else ''}{integer(lookup[x]['views'])}播放，{lookup[x]['url']}" for x in ids)
        text+=f'\n\nWhy（假设）：{why}\n\nLearning：{learning}\n\nAction：{action}\n\nKPI：{kpi}\n\n可信度：来源事实高，效果解释低。状态与结果：{json.dumps(st.session_state.radar_actions.get(id,{}),ensure_ascii=False)}\n'
    return text


def insights_page():
    st.title('Insights · 洞察与策略');context();ins=current_insights();a,b,c=st.tabs(['核心Learning','行动与测试结果','历史与更新'])
    with a:
        st.caption(f'{len(ins)}条符合当前筛选证据范围的观察 / 待验证假设；不会因无数据而生成竞品趋势。')
        lookup={p['id']:p for p in selected()}
        for id,brand,ids,title,finding,why,learning,action,kpi,priority in ins:
            with st.container(border=True):
                st.subheader(title);st.caption(f'{brand} · 观察 / 待验证假设 · 样本n={len(ids)}')
                st.markdown('**Finding** '+finding)
                st.markdown('**Evidence**')
                for x in ids:
                    p=lookup[x];st.markdown(f"- [{p['title']}]({p['url']})：{'约' if p.get('views_approx') else ''}{integer(p['views'])}播放；{post_date(p)}")
                st.markdown('**Why（可能原因）** '+why);st.markdown('**Learning** '+learning);st.success('**Action** '+action)
                st.caption('可信度：来源事实高，效果解释低。高播放不等于高购买意愿。')
        if not ins:st.warning('当前筛选不足以支持已有洞察；扩大时间范围或切换品牌。')
        st.download_button('↓ 导出当前洞察报告',insight_markdown().encode(),file_name=f'tomorise-insights-{CUTOFF}.md',mime='text/markdown')
        st.subheader('Tomorise下月12条试验排期')
        st.write('2条上层 / 6条中层 / 4条下层。它是按20%/50%/30%目标取整的运营建议，非已验证最优比例；下月可轮换3/6/3。')
        if 'DgxqHxMJPDJ' in lookup:
            st.caption('用户评论个案：Nikol原帖有一条评论质疑销售承诺与服务一致性，另有多条赞许资源有用。仅单帖可见评论，存在偏差，不外推整个北美市场。')
    with b:
        for id,brand,ids,title,finding,why,learning,action,kpi,priority in ins:
            current=st.session_state.radar_actions.get(id,{})
            with st.form('action_'+id):
                st.markdown(f'**{priority} · {title}**');st.write(action);st.caption('KPI：'+kpi)
                status=st.selectbox('状态',['待执行','测试中','已验证','暂缓'],index=['待执行','测试中','已验证','暂缓'].index(current.get('status','待执行')))
                note=st.text_area('实际测试数据 / 后续Learning',current.get('note',''))
                if st.form_submit_button('保存会话记录'):
                    st.session_state.radar_actions[id]={'status':status,'note':note,'updated':datetime.now(TZ).isoformat()};st.rerun()
        st.caption('当前为会话工作区；下载备份后可恢复。公开部署不接受匿名修改源数据库。')
    with c:
        st.write('每周一09:00（Asia/Shanghai）由本聊天的定时更新任务核查公开数据、更新版本并发布。')
        st.caption('调度不由访问页面触发。登录/平台限制导致失败时保留上次值并记录缺口，不宣称已成功。')
        runs=DATA['meta'].get('update_history',[{'date':str(CUTOFF),'status':'初始公开定向采样','posts':len(DATA['posts'])}])
        st.dataframe(pd.DataFrame(runs),hide_index=True,width='stretch')
        st.caption('当前模板化Learning只有在证据仍位于选中范围时展示；新增内容需完成分类与复核后再生成新结论。')


# Shared entrypoint: the month widget is outside pages so navigation preserves it.
with st.sidebar:
    st.markdown('## 🌱 TomoRise')
    st.caption('市场情报 · 北美 Math & ELA')

page_ref={}
def render_page(name):
    getattr(page_ref['dashboard'],name)()

pg=st.navigation([
    st.Page(lambda:render_page('overview'),title='Overview｜总览',default=True,url_path='overview'),
    st.Page(lambda:render_page('social'),title='Social Media｜社媒',url_path='social'),
    st.Page(lambda:render_page('kol'),title='KOL｜达人合作',url_path='kol'),
    st.Page(lambda:render_page('insights'),title='Insights｜洞察',url_path='insights')])
page_name={'Overview｜总览':'overview','Social Media｜社媒':'social','KOL｜达人合作':'kol','Insights｜洞察':'insights'}[pg.title]
ui.banner(page_name)
month,start,end,period_label=ui.periods(CUTOFF)
with st.sidebar:
    st.divider()
    brands=st.multiselect('品牌',[b['name'] for b in DATA['brands']],key='radar_brands',placeholder='全部4家品牌')
    platform=st.selectbox('平台',['全部','Instagram','Facebook','TikTok','YouTube'],key='radar_platform')
    query=st.text_input('搜索内容 / 账号 / CTA',key='radar_query').strip()
    st.caption('全页面共享品牌、平台、月份和关键词。月内分类筛选同步用于本页表现与榜单。')
    st.caption('数据快照：'+str(CUTOFF))
    st.caption('每周一09:00 · Asia/Shanghai')
    if (datetime.now(TZ).date()-CUTOFF).days>7:st.warning('数据超过7天未更新，请查看更新日志。')

all_posts=core.normalized(DATA,st.session_state.radar_edits)
creator_lookup={c['id']:c for c in DATA['creators']}
for p in all_posts:
    profile=creator_lookup.get(p.get('creator'),{})
    p['creator_profile']=profile
    p['creator_category']=profile.get('category','待核验')
history=core.filter_posts(all_posts,brands,platform,query)
current=core.within(history,start,end)
page_ref['dashboard']=Dashboard(DATA,history,current,start,end,month,period_label,{'csv_bytes':csv_bytes,'post_detail':post_detail,'cards':cards,'root':ROOT})
pg.run()

with st.expander('数据来源、覆盖与维护'):
    source=pd.DataFrame([{'品牌':a['brand'],'平台':a['platform'],'Handle':a['handle'],'粉丝原始值':a['followers_raw'],'区域':a['market'],'等级':a['level'],'主页':a['url'],'采集':a['observed_on'],'依据':a['evidence']} for a in DATA['accounts'] if matches(a)])
    st.dataframe(source,hide_index=True,width='stretch',column_config={'主页':st.column_config.LinkColumn(display_text='打开 ↗')})
    st.caption('A=官网直链；B=主页/品牌关联；C=候选，不计入正式确认。其他平台目前只有账号信息，无逐帖数据。')
    st.caption('原始data.json和封面随GitHub版本持久保存；自动数据连接/API尚未接入。现有每周更新为公开页面核查任务。')
    state={'edits':st.session_state.radar_edits,'favorites':st.session_state.radar_favorites,'actions':st.session_state.radar_actions}
    st.download_button('下载修正 / 收藏 / 行动备份',json.dumps(state,ensure_ascii=False,indent=2).encode(),file_name='tomorise-workspace.json',mime='application/json')
    upload=st.file_uploader('恢复会话备份',type='json')
    if upload and st.button('恢复备份到当前会话'):
        try:
            obj=json.load(upload);ids={p['id'] for p in DATA['posts']}
            if set(obj)!={'edits','favorites','actions'} or not isinstance(obj['edits'],dict) or not isinstance(obj['favorites'],list) or not isinstance(obj['actions'],dict):raise ValueError('备份结构无效')
            if set(obj['edits'])-ids or set(obj['favorites'])-ids:raise ValueError('包含未知帖子ID')
            for v in obj['edits'].values():
                if not isinstance(v,dict) or set(v)-{'layer','summary','note','edited_at'} or v.get('layer','上层') not in ('上层','中层','下层'):raise ValueError('修正字段无效')
                if any(not isinstance(x,str) or len(x)>20000 for x in v.values()):raise ValueError('修正内容无效')
            for key,value in obj['actions'].items():
                if key not in {i[0] for i in LEARNINGS} | {'test:'+p['platform']+':'+p['id'] for p in DATA['posts']} or not isinstance(value,dict) or value.get('status','待执行') not in ('待执行','测试中','已验证','暂缓'):raise ValueError('行动记录无效')
            st.session_state.radar_edits=obj['edits'];st.session_state.radar_favorites=obj['favorites'];st.session_state.radar_actions=obj['actions'];st.rerun()
        except (ValueError,TypeError,KeyError) as e:st.error('导入失败：'+str(e))

st.caption('Tomorise Radar · 中文展示 / 英文原文 · 当前内容分析仅Caption，不能冒充完整视频解读。')
