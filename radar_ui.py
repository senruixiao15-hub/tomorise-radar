"""LATAM-inspired reusable rendering, scoped to TomoRise's green identity."""
from __future__ import annotations
import base64
import html
import json
import math
from collections import Counter
from datetime import date,datetime,timedelta
import pandas as pd
import altair as alt
import streamlit as st
import radar_core as core

E=lambda x:html.escape(str(x if x is not None else 'N/A'))

SECTIONS={
'overview':[('metrics','时间与核心数据'),('findings','近期核心发现'),('brands','近期品牌重点'),('feed','近期动态'),('library','值得打开的真实内容')],
'social':[('reports','周报与月报'),('brands','品牌监测概览'),('posts','具体发帖'),('performance','竞品官号表现'),('views','高播放榜'),('engagement','高互动榜'),('updates','数据更新')],
'kol':[('reports','周报与月报'),('changes','最新变化'),('strategy','竞品打法分析'),('posts','逐帖记录'),('scale','月度KOL规模'),('ranking','播放榜'),('editor','编辑看板'),('updates','Modash更新')],
'insights':[('top','达人视频TOP 5'),('creators','近期建议关注的达人'),('social','社媒内容洞察'),('tests','TomoRise可以测试的方向')]}

STYLE='''<style>
.stApp{background:#f5f7f3;color:#243a30}.block-container{max-width:1560px;padding:2.3rem 2.7% 4rem}
h1,h2,h3{color:#173c2f!important}h2{font-size:21px!important}h3{font-size:17px!important}
.tr-hero{background:#173c2f;color:#fff;border-radius:13px 13px 0 0;padding:16px 24px 23px}
.tr-top{display:flex;justify-content:space-between;border-bottom:1px solid #50715e;padding-bottom:10px;font-size:13px}.tr-top b{color:#d1dfae}
.tr-hero h1{color:white!important;font-size:30px!important;margin:16px 0 7px;padding:0}.tr-hero p{color:#e0eade;margin:8px 0 16px;font-size:14px}.tr-tags span{display:inline-block;border:1px solid #799382;border-radius:20px;padding:4px 10px;margin-right:9px;font-size:12px}
.tr-nav{display:flex;gap:19px;flex-wrap:wrap;background:white;border-bottom:1px solid #dce5da;padding:14px 18px;margin-bottom:8px}.tr-nav a{color:#244f3a!important;font-size:14px;font-weight:650;text-decoration:none!important}.tr-nav a:hover{text-decoration:underline!important;text-underline-offset:6px}
.tr-heading{scroll-margin-top:80px;font-weight:700;font-size:21px;color:#173c2f;margin:26px 0 12px}
.tr-table{width:100%;overflow:auto;background:white;border:1px solid #dfe6dc;border-radius:10px}.tr-table table{width:100%;border-collapse:collapse;font-size:13px;line-height:1.65}.tr-table th{background:#eaf0e6;color:#264d39;text-align:left;white-space:nowrap}.tr-table td,.tr-table th{padding:12px;border-bottom:1px solid #e4e9e1;vertical-align:top;overflow-wrap:anywhere}.tr-table tr:nth-child(even){background:#fafbf8}.tr-table td.content{min-width:250px;width:30%}.tr-table td.hl{min-width:185px;width:21%}.tr-table td.metrics{min-width:105px}.tr-table a{color:#316c4a;text-decoration:none}.tr-posts table{min-width:1420px}.tr-posts td:nth-child(1){min-width:95px}.tr-posts td:nth-child(2){min-width:100px}.tr-posts td:nth-child(3){min-width:145px}.tr-posts td:nth-last-child(2){min-width:150px}.tr-posts td:last-child{min-width:76px}.tr-table summary{cursor:pointer;color:#316c4a;font-size:12px;margin-top:9px}.tr-table details{max-width:570px}.tr-table pre{white-space:pre-wrap;font-family:inherit;font-size:12px;max-width:570px}.tr-hl{border-left:3px solid #b0c78f;padding:5px 9px;background:#f0f4e7}.tr-meta{font-size:12px;color:#71806f}.tr-brief{background:white;padding:17px 20px;border:1px solid #dfe6dc;border-radius:11px;font-size:14px;line-height:1.65}.tr-brief strong{display:block;color:#244f3a;margin:10px 0 3px}.tr-brief ul{padding-left:19px;margin:4px 0}.tr-brief a{font-size:12px;color:#316c4a}.tr-story{background:white;border-bottom:1px solid #dfe6dc;padding:13px 0;line-height:1.7}.tr-story b{color:#214f37}
[data-testid="stMetric"]{background:white;border:1px solid #dfe6dc;border-radius:10px;padding:15px}[data-testid="stMetricValue"]{font-size:27px!important}
@media(max-width:800px){.tr-hero{padding:14px}.tr-hero h1{font-size:25px!important}.tr-nav{gap:12px}.tr-table th{font-size:11px}.tr-table td{font-size:12px}.tr-table td.content{min-width:220px}}
</style>'''

def fmt(v,rate=False):
    if v is None or (isinstance(v,float) and math.isnan(v)):return 'N/A'
    return f'{v:.2f}%' if rate else f'{v:,.0f}' if isinstance(v,(float,int)) else str(v)

def link(url,label='查看原帖'):
    return f'<a href="{E(url)}" target="_blank" rel="noopener noreferrer">{E(label)} ↗</a>' if core.valid_url(url) else 'N/A'

def table(headers,rows):
    if not rows:st.caption('当前范围没有可引用记录。');return
    st.html('<div class="tr-table"><table><thead><tr>'+''.join(f'<th>{E(h)}</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{x}</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table></div>')

def banner(page):
    title,sub={
    'overview':('北美多学科竞品营销总览','快速了解竞品近期在做什么，以及哪些真实内容值得进一步研究。'),
    'social':('北美多学科竞品社媒监测','追踪竞品社媒动态、内容策略及帖子表现，发现值得关注的营销趋势与内容创意。'),
    'kol':('北美竞品达人合作监测','查看竞品合作的达人、内容植入方式与表现，积累可复核的合作参考。'),
    'insights':('从竞品案例到TomoRise测试方向','结合Grades 1–9的Math & ELA业务，把有证据的观察转成Calendar与KOL Brief。')}[page]
    st.html(STYLE+f'<div class="tr-hero"><div class="tr-top"><b>TomoRise · 市场情报</b><span>北美市场</span></div><h1>{title}</h1><p>{sub}</p><div class="tr-tags"><span>北美市场</span><span>Math &amp; ELA</span><span>K–12教育</span></div></div>')
    st.html('<nav class="tr-nav" aria-label="页面模块">'+''.join(f'<a href="#{page}-{slug}" target="_self">{name}</a>' for slug,name in SECTIONS[page])+'</nav>')

def section(page,slug):
    label=dict(SECTIONS[page])[slug]
    st.html(f'<div id="{page}-{slug}" class="tr-heading" role="heading" aria-level="2">{label}</div>')

def navigation(page):
    # Adapted from LATAM's social_navigation; runs within Streamlit HTML, no iframe navigation.
    st.html('''<script>(()=>{const nav=document.querySelector('.tr-nav');if(!nav)return;window.tomoNav?.abort();const c=new AbortController();window.tomoNav=c;nav.querySelectorAll('a').forEach(a=>a.addEventListener('click',e=>{const t=document.getElementById(a.hash.slice(1));if(t){e.preventDefault();t.scrollIntoView({block:'start',behavior:'smooth'});}}, {signal:c.signal}));})();</script>''',unsafe_allow_javascript=True)

def periods(cutoff):
    # A widget rendered in the shared entrypoint preserves month on every page.
    today=datetime.now(core.TZ).date()
    left,right=st.columns([1,4])
    year=left.selectbox('统计年份',range(max(today.year,cutoff.year),2025,-1),key='radar_year',label_visibility='collapsed')
    month=right.selectbox('统计周期',range(13),index=today.month,format_func=lambda n:f'{year}全年' if n==0 else f'{n}月',key='radar_month',label_visibility='collapsed')
    lo,hi=core.period_bounds(month,cutoff,year)
    label=f'{year}全年' if month==0 else f'{year}年{month}月'
    st.caption(f'{label} · 统计截至 {cutoff} · 有效数据 {lo}—{hi if hi>=lo else "尚无有效日期"} · Asia/Shanghai')
    return month,lo,hi,label

def detail_html(p):
    src=p.get('thumbnail');cover=f'<img src="{E(src)}" alt="帖子封面" style="max-width:220px;max-height:230px;object-fit:contain">' if src and src.startswith('data:image/') else '<small>封面 N/A</small>'
    fields=[('点赞',fmt(p.get('likes'))),('评论',fmt(p.get('comments'))),('分享（单列）',fmt(p.get('shares'))),('收藏',fmt(p.get('saves'))),('ER by Views',fmt(p['er_views'],True)),('ER by Followers',fmt(p['er_followers'],True)),('粉丝快照',fmt(p.get('followers'))+' · '+p.get('followers_observed_on','N/A')),('内容分类',p['category']),('内容层级',p['layer']),('内容形式',p['format']),('产品卖点',p.get('selling_points','待核验')),('CTA原文',p.get('cta') or '无明确CTA'),('合作性质',p.get('collaboration')),('合作证据',p.get('evidence')),('分析输入',p.get('analysis_status')),('采集时间',p.get('observed_on')),('数据来源',p.get('metrics_note','Instagram公开页面')),('日期说明',p.get('published_evidence_note','原帖时间换算至Asia/Shanghai')),('Post ID',p['key'])]
    fields += [('指标观测时间',json.dumps(p.get('metric_observed_on',{}),ensure_ascii=False) or '按采集时间'),('ER缺失说明','赞评或分母缺失，或观测日期不一致时不计算；不把历史赞评与新播放量拼成当期ER。')]
    audience=p.get('creator_profile',{})
    fields += [('美国受众（Modash估计）',fmt(audience.get('audience_us'),True)),('年龄 / 性别',audience.get('audience_demographics','待核验'))]
    return '<details><summary>展开完整数据与原文</summary>'+cover+''.join(f'<div><b>{E(k)}：</b>{E(v)}</div>' for k,v in fields)+f'<b>Original Caption</b><pre>{E(p.get("caption"))}</pre><b>中文翻译（据配文）</b><pre>{E(p.get("translation","待补充；未虚构视频画面"))}</pre></details>'

def records(ps,key,mode='social',ranked=False,page_size=10):
    if not ps:st.info('当前筛选没有已收录帖子。');return
    start=0
    if len(ps)>page_size:
        page=st.selectbox('页码',range(1,math.ceil(len(ps)/page_size)+1),key=f'{key}_page_{st.session_state.get("radar_month")}_{len(ps)}')
        start=(page-1)*page_size
    headers= ['日期','品牌','来源','平台 / 账号','内容简介','Highlight','CTA','原帖'] if mode=='feed' else ['发布日期','品牌','达人 / 类型 / 粉丝' if mode=='kol' else '平台','内容','Highlight','播放量','互动数','ER by Views','CTA','原帖']
    rows=[]
    for i,p in enumerate(ps[start:start+page_size],start+1):
        c=f'<b>{"#"+str(i)+" · " if ranked else ""}{E(p["title"])}</b><br>{E(p["summary"])}'+detail_html(p)
        account=link(p.get('creator_profile',{}).get('url',f'https://www.instagram.com/{p["account"]}/'),'@'+p['account'])
        if mode=='feed':cells=[E(p['date']),E(p['brand']),E(p['source']),E(p['platform'])+'<br>'+account,c,'<div class="tr-hl">'+E(p['highlight'])+'</div>',E(p.get('cta') or '无明确CTA'),link(p['url'])]
        else:
            identity=(account+'<br>'+E(p.get('creator_category','待核验'))+'<br>'+fmt(p.get('followers'))+' · '+p['tier']+'<br><small>'+E(p.get('collaboration'))+'</small>') if mode=='kol' else E(p['platform'])+'<br>'+account
            cells=[E(p['date']),E(p['brand']),identity,c,'<div class="tr-hl">'+E(p['highlight'])+'</div>',('≈ ' if p.get('views_approx') else '')+fmt(p.get('views')),fmt(p['interactions']),fmt(p['er_views'],True),E(p.get('cta') or '无明确CTA'),link(p['url'])]
        rows.append('<tr>'+''.join(f'<td class="{"content" if j==4 and mode=="feed" or j==3 and mode!="feed" else "hl" if j==5 and mode=="feed" or j==4 and mode!="feed" else "metrics" if j in (5,6,7) and mode!="feed" else ""}">{cell}</td>' for j,cell in enumerate(cells))+'</tr>')
    st.html('<div class="tr-table tr-posts"><table><thead><tr>'+''.join(f'<th>{E(h)}</th>' for h in headers)+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>')
    a=core.aggregate(ps);st.caption(f'已收录 n={len(ps)} · Views有效 {a["n_views"]}/{len(ps)} · 赞评完整 {a["n_interactions"]}/{len(ps)} · ER-V有效 {a["n_er"]}/{len(ps)} · 全量覆盖率未知')

def export_frame(ps):
    return pd.DataFrame([{'Post ID':p['key'],'日期':p['date'],'品牌':p['brand'],'来源':p['source'],'平台':p['platform'],'账号':p['account'],'标题':p['title'],'视频内容简介':p['summary'],'Highlight':p['highlight'],'Views':p.get('views'),'Likes':p.get('likes'),'Comments':p.get('comments'),'Shares（单列）':p.get('shares'),'互动数 Likes+Comments':p['interactions'],'ER by Views %':p['er_views'],'ER by Followers %':p['er_followers'],'内容层级':p['layer'],'CTA':p.get('cta'),'合作性质':p.get('collaboration'),'原帖':p['url'],'采集时间':p.get('observed_on'),'指标说明':p.get('metrics_note','Instagram公开页面')} for p in ps])

def filters(ps,key):
    original=ps;cols=st.columns(3)
    for col,field,label in zip(cols,['category','layer','format'],['内容分类','内容层级','内容类型']):
        choice=col.selectbox(label,['全部',*sorted({p[field] for p in original})],key=key+field)
        if choice!='全部':ps=[p for p in ps if p[field]==choice]
    order=st.selectbox('排序',['发布日期','播放量','互动数','评论量','ER by Views','ER by Followers'],key=key+'sort')
    metric={'播放量':'views','互动数':'interactions','评论量':'comments','ER by Views':'er_views','ER by Followers':'er_followers'}.get(order,'date')
    return sorted(ps,key=lambda p:(p.get(metric) is not None,p.get(metric) or 0,p['key']),reverse=True)

def report_text(brief,label):
    return f'# {label}\n\n## Summary｜核心总结\n{brief["summary"]}\n\n## Highlights｜值得关注\n'+''.join(f'- {b}：{s} [查看原帖]({u})\n' for b,s,u in brief['highlights'])+'\n## TomoRise可测方向\n'+''.join('- '+i+'\n' for i in brief['ideas'])

def render_brief(ps,brief,period):
    a=core.aggregate(ps)
    cases=''.join(f'<div class="tr-hl"><b>{E(b)}</b> {E(s)} {link(u)}</div>' for b,s,u in brief['highlights'])
    ideas=''.join('<li>'+E(x)+'</li>' for x in brief['ideas'])
    st.html(f'<div class="tr-brief"><small>{E(period)} · n={len(ps)} · Views有效{a["n_views"]} · 赞评完整{a["n_interactions"]} · 正文{brief["words"]}字</small><strong>Summary｜核心总结</strong>{E(brief["summary"])}<strong>Highlights｜值得关注</strong>{cases or "无可引用案例"}<strong>TomoRise可测方向</strong><ul>{ideas}</ul>{"证据不足，暂不生成方向。" if not ideas else ""}</div>')

def reports(ps,history,lo,hi,key):
    # Same compact two-column structure and latest-observed natural week as LATAM.
    left,right=st.columns(2,gap='medium');monthly=core.build_brief(ps,scope='kol' if key=='kol' else 'organic')
    with left:
        st.subheader('年度总结 · Annual Report' if st.session_state.radar_month==0 else '月报 · Monthly Report')
        render_brief(ps,monthly,f'{lo}—{hi}')
        st.download_button('导出月度总结',report_text(monthly,str(lo)).encode(),file_name=f'{key}-monthly-{lo}.md',key=key+'monthly_export')
    with right:
        st.subheader('周报 · Weekly Report');options=core.weeks(lo,hi)
        if not options:st.caption('所选月份尚无有效日期。');return
        labels=[x[0] for x in options];chosen=st.selectbox('自然周',labels,index=core.default_week(ps,options),key=f'{key}_week_{st.session_state.radar_month}')
        _,a,b,monday=options[labels.index(chosen)];week=core.within(ps,a,b);past=core.within(history,monday-timedelta(days=7),monday-timedelta(days=1))
        brief=core.build_brief(week,past,True,'kol' if key=='kol' else 'organic',[p['key'] for p in core.pick_cases(ps,2)])
        render_brief(week,brief,f'{a}—{b}')
        st.download_button('导出本周总结',report_text(brief,str(a)).encode(),file_name=f'{key}-weekly-{a}.md',key=key+'weekly_export')
    st.caption('报告由当前真实样本及审核过的案例规则生成；非实时调用外部AI。月报归纳表达，周报比较已收录样本，不把缺失数据当作策略变化。')

def performance(ps):
    rows=[];chart=[]
    for brand in dict.fromkeys(p['brand'] for p in ps):
        g=[p for p in ps if p['brand']==brand];a=core.aggregate(g)
        rows.append([E(brand),len(g),fmt(a['views']),fmt(a['mean_views']),fmt(a['median_views']),fmt(a['interactions']),fmt(a['mean_interactions']),fmt(a['mean_er'],True),f'{a["n_views"]} / {a["n_interactions"]} / {a["n_er"]}'])
        chart.append({'品牌':brand,'总播放量':a['views'],'总互动数':a['interactions'],'平均ER-V':a['mean_er']})
    table(['品牌','样本','总播放','平均播放','播放中位数','总互动','平均互动','平均ER-V','有效Views / 互动 / ER'],rows)
    if not ps:return
    for col,metric in zip(st.columns(3),['总播放量','总互动数','平均ER-V']):
        with col:
            st.caption(metric);frame=pd.DataFrame(chart).dropna(subset=[metric])
            if len(frame):st.altair_chart(alt.Chart(frame).mark_bar(color='#49795d').encode(y='品牌:N',x=alt.X(metric+':Q'),tooltip=list(frame.columns)).properties(height=170),width='stretch')
            else:st.caption('N/A：无有效数据')
    best=core.ranked(ps,'views',1)
    if best:
        p=best[0];g=[x for x in ps if x['brand']==p['brand']];a=core.aggregate(g)
        st.markdown(f'**{p["brand"]}** 的「{p["title"]}」在已知播放样本中居首。[查看原帖]({p["url"]})')
        if a['n_views']>=2 and a['views']:st.caption(f'该帖占品牌样本播放约{p["views"]/a["views"]:.0%}；单帖中位数{fmt(a["median_views"])}。少数高播放可拉高均值；不同发布时长和账号规模不宜直接推断转化。')

def brand_comparison(ps,brand_names):
    rows=[]
    for brand in brand_names:
        ss=[p for p in ps if p['brand']==brand and p['scope']=='organic'];ks=[p for p in ps if p['brand']==brand and p['scope']=='kol'];g=ss+ks
        sample=core.pick_cases(g,1)
        rows.append([E(brand),E(core.common(ss,'topic')),E(core.common(ks,'creator_category')) if ks else '本期未收录',E(core.common(g,'selling_points')),E(core.common(g,'cta_type')),E(sample[0]['highlight'])+ ' '+link(sample[0]['url']) if sample else '待补样本'])
    table(['品牌','社媒内容重点','KOL合作重点','产品卖点','CTA','营销亮点'],rows)

def kol_strategy(ps,brand_names):
    rows=[]
    for brand in brand_names:
        g=[p for p in ps if p['brand']==brand];authors={(p['platform'],p['account']) for p in g};counts=Counter((p['platform'],p['account']) for p in g)
        if not g:rows.append([E(brand),'本期未收录','N/A','N/A','N/A','N/A']);continue
        sample=core.pick_cases(g,1)[0]
        rows.append([E(brand),f'{len(authors)}人 / {len(g)}帖<br>'+E(core.common(g,'creator_category')),E(core.common(g,'tier'))+'<br>'+E(core.common(g,'style')),E(core.common(g,'selling_points')),E(sample['highlight'])+' '+link(sample['url']),E(core.common(g,'cta_type'))+f'<br>样本内重复合作 {sum(n>1 for n in counts.values())}人'])
    table(['品牌','类型及规模（含疑似）','等级 / 形式','产品卖点','植入方式及案例','CTA / 重复'],rows)
    st.caption('合作规模仅指收录样本；粉丝及受众是观测快照，未知画像标待核验。重复=本期同平台同账号≥2帖，不等于已确认长期合约。')

def scale(ps,brand_names,month):
    year=st.session_state['radar_year']
    ps=[post for post in ps if post['date'].year==year]
    rows=core.monthly_scale(ps,brand_names,year);frame=pd.DataFrame(rows)
    st.caption(f'{year}年1–12月 · 沿用品牌/平台/内容筛选；选中月份突出显示。0仅表示台账未收录，不能解释为实际没有合作。')
    available=frame[frame['已收录帖数']>0].copy()
    if len(available):
        available['选中月份']=available['月份'].eq(f'{year}-{month:02d}') if month else True
        for col,metric in zip(st.columns(2),['已收录达人数','已收录帖数']):
            with col:st.altair_chart(alt.Chart(available).mark_bar().encode(x=alt.X('月份:N',scale=alt.Scale(domain=[f'{year}-{m:02d}' for m in range(1,13)])),y=metric+':Q',color='品牌:N',opacity=alt.condition('datum.选中月份',alt.value(1),alt.value(.3)),tooltip=['月份','品牌',metric]).properties(height=230),width='stretch')
    st.dataframe(frame,hide_index=True,width='stretch')
    chosen=ps if month==0 else [p for p in ps if p['date'].month==month]
    unique={ (p['platform'],p['account']):p for p in chosen }
    for col,field,label in zip(st.columns(2),['tier','creator_category'],['本期达人等级（去重）','本期达人类型（去重）']):
        with col:
            st.caption(label);counts=Counter(p[field] for p in unique.values())
            if counts:st.bar_chart(pd.DataFrame({'维度':list(counts),'人数':list(counts.values())}).set_index('维度'),color='#49795d')
            else:st.caption('当前月份没有已收录达人。')

def curated(ps,legacy_cards):
    choice=st.radio('参考库展示',['编辑精选','全部真实内容'],horizontal=True,key='library_view')
    cases=core.pick_cases(ps,6) if choice=='编辑精选' else ps
    # Keep the existing thumbnail card renderer and original links; select editorial
    # diversity instead of silently turning this reference library into a leaderboard.
    if not cases:st.caption('当前月份没有可引用的真实内容。');return
    legacy_cards(cases)
    table(['内容参考','为什么值得打开','原帖'],[[E(p['title']),E(p['highlight']),link(p['url'])] for p in cases])
