"""Shared normalization, periods and evidence-led editorial rules for TomoRise.

Generic period/report-selection patterns adapted from the local LATAM dashboard;
all case descriptions and recommendations here refer only to TomoRise's sources.
"""
from __future__ import annotations
import calendar
import copy
import re
from collections import Counter
from datetime import date, datetime, timedelta
from statistics import mean, median
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

TZ = ZoneInfo('Asia/Shanghai')
NA = 'N/A'
CONFIRMED = '已确认商业合作'

# These are interpretations of saved captions, never descriptions of unseen footage.
CASE_ROWS = [
('Dg3Ul6ph6b4','家庭共鸣','用圣诞歌词双关表达家庭开销，先与家长建立日常共鸣。','把家庭作业小烦恼做成轻松共鸣内容','从家长熟悉的生活情绪切入，再引出辅导需求。','上层','用家长辅导作业的常见口头禅做一条共鸣内容；不夸大学习效果。','情绪共鸣','配文玩梗','圣诞开始越来越“费钱”了。'),
('DgyOdQfIgfv','阅读答疑','用“家长打开12个标签页”引出阅读分级困惑，让专业术语变得可理解。','用老师答疑解释阅读分级与理解能力','家长可据此理解阅读难度、流利度和理解能力并非一回事。','中层','请真人老师解释“读得流利是否等于读懂”，承接广告用户的课程疑问。','教育专家、阅读理解','专家讲解（据配文）','孩子拿到了阅读等级，你却打开了12个网页。Lexile、GRL、DRA、AR中，有些描述文本难度，有些看朗读流利度及理解程度，所以结果不总是一致。教育专家Claire Smizer解释这些字母和数字代表什么，以及它们如何帮助你了解孩子的阅读。想了解更多，请点主页链接。'),
('DgddjCaI6tu','作业与独立思考','先说家长每天经历的作业冲突，再给提示方法，最后才邀请试听。','用具体提示展示老师如何帮助孩子独立解题','把教育建议放在试听邀请之前，便于承接尚未建立信任的家长。','中层','拍真实老师给提示而不代答的课堂片段，结尾说明Math试听怎么预约。','独立学习、Demo','家长痛点（据配文）','如果家里的作业时间也是这样，也许该换种方式了。研究显示，给孩子更多作业自主权与更好的学业结果相关。试着退后一步、给些提示，让孩子自己想办法。如果每晚还是一场争执，点主页链接预约Brighterly演示课。（研究说法为品牌原文，未独立核验。）'),
('Dg-hBo8ofY4','作业与独立思考','用“AI答案对不对”提出家长可直接追问的问题，再用免费指南承接评论。','测试“评论领学习清单”的低门槛承接','给家长一个具体可用的问题，比泛讲思维能力更容易理解。','中层','同主题分别测试评论领Math/ELA提问清单与免费试听，记录有效领取及到课。','数学推理、批判性思考','家长教育图文','下次孩子用AI解数学题时，再问一句：你怎么知道这个答案合理？家长希望孩子善用AI，也能质疑答案、作出判断并独立思考。数学是很好的起点。Cuemath鼓励孩子探索不同解法、质疑假设并解释推理。想培养这种思考能力？评论MATHFIT，获取创始人的免费家长指南。'),
('Dg76fk3N8XG','数学趣味挑战','问题强调“你怎么确定”，把数学挑战从猜答案转为解释推理。','做有解题提示的分年级数学挑战','谜题可吸引参与，也能展示一对一教学重视思考过程。','上层','每条只设一道符合Grades 1–9年级难度的题，老师提示后引导免费测评。','数学推理、MathFit测评','数学挑战（据配文）','下次孩子解出数学题，试着问：你怎么确定？以棋盘骨牌题为例，孩子可能花时间不断摆放，也可能发现棋盘规律，不必试遍每种排列就能回答。这样的发现让数学有成就感。想了解孩子的数学水平？通过主页链接预约免费MathFit测评。'),
('Dg7x9qNiV0o','考试规划','用考试出分节点把“接下来做什么”拆成清单，顺势带出一对一辅导。','把学期反馈转成家长可执行的学习计划','有明确时间节点的清单可作为家长决策参考；SAT定位需改为目标年级。','下层','用学校进度报告做Math/ELA常见问题答疑，附真实试听流程。','一对一SAT辅导、免费试听','备考清单','SAT本周五12月18日出分，接下来怎么办？先对比目标院校分数范围；如要重考，文案称3月6日考试还有约11周、2月19日报名截止；再用成绩报告找薄弱技能。无法登录College Board可提前重设密码。想提分，可与一对一SAT导师制订计划，主页链接预约免费试听，收藏并转给参加12月SAT的朋友。（日期为品牌原文，未独立核验。）'),
('Dg5auPlFW9P','数学趣味挑战','把题目和四个选项直接给家长，评论作答后才进入试听引导。','做家长和孩子都能参与的数学选择题','低参与门槛适合初期曝光，教学解释可补充信任。','上层','将几何题适配目标年级，公布答案时讲清思路，再介绍真人导师。','免费SAT试听','几何选择题','你能求出高度吗？直角三角形面积48平方厘米、底边12厘米，高是多少？A 4、B 6、C 8、D 24。在评论区留下答案。主页链接可预约免费SAT试听。'),
('Dg0FshZkVyA','数学趣味挑战','“先评论再看答案”把易错题变成参与任务，文案再解释运算顺序。','用易错题加老师讲解做每周数学小栏目','具体错误更适合展示教学方法，不能只停留在答案投票。','上层','用20秒题目吸引作答，再用真人老师说明常见误区，记录有效答题评论。','专家一对一、免费试听','运算顺序挑战','多数学生会算错：6÷2×3等于1还是9？先评论答案，再看视频。乘除优先级相同，应该从左到右计算。加题：10−4+2等于多少？评论并收藏供考试复习。需要数学或SAT帮助，可通过主页链接预约eTutorWorld专家一对一免费试听。'),
('DgxqHxMJPDJ','家长推荐','从“家长不擅长备考”切入，把专业导师、练习资料和灵活排课串成解决办法。','让目标年级家长解释为什么需要真人导师','可参考家长角色和产品植入，但高中备考受众不能直接当作低年级用户。','中层','KOL先确认家有Grades 1–9孩子，再用真实试课说明导师如何支持家庭。','真人一对一、导师匹配、录播复习','家长推荐（据配文）','怎么已经开始聊SAT了？如果高中孩子有远大目标，家长又不想给紧张的日程增加压力，备考会很难安排。因此我与Varsity Tutors合作，介绍符合家庭时间的一对一真人在线SAT/ACT辅导。学生还可获得练习测试、个性化指南、自定义测验和可回看的课堂录像。点主页链接匹配SAT导师。#ad'),
('DgsQireNH6x','家长推荐','承认家长辅导能力的边界，让“找专业帮助”的理由先于品牌出现。','让妈妈达人从辅导边界谈专业支持','借鉴真实家庭需求，具体年级和受众地区仍须核验。','中层','请低年级妈妈达人分享一次真实学习难题，再介绍Math/ELA试听体验。','一对一、导师匹配、练习资料','妈妈推荐（据配文）','我想尽力支持女儿进入梦想学校，但辅导SAT不是我的专长。因此我与Varsity Tutors合作，为她提供一对一辅导、匹配导师及练习测试和学习指南，让我知道自己给予了支持。#ad'),
('DfnyVJBjnZp','课堂与反馈','用老师对孩子某一次表达的具体肯定，说明信心如何在课堂互动中建立。','把真人老师的具体反馈做成信任素材','比笼统说“建立信心”更具体；仍需完整复核视频。','中层','使用获授权的课堂片段，保留老师提问、孩子回答和具体反馈，说明ELA课程价值。','具体反馈、正向鼓励','课堂片段（待视频复核）','她读得很有感情，导师注意到了。文案邀请看Amanda复述Lux台词时孩子的表情，以及那声“谢谢”。鼓励具体到某次表现时，感受会不同。上次有人注意到你孩子的努力，是什么时候？（仅翻译配文，不表示已核验画面。）'),
('DehpnVfIzBp','测评与课程体验','把测评时长、四个能力维度和报告交付说清楚，降低家长对预约内容的不确定。','用清晰交付解释免费试听或测评','广告到访家长需要理解会发生什么，而不仅是看到免费两个字。','下层','用一页说明试听时长、真人老师如何判断学习需求和课后反馈内容。','55分钟MathFit、四维报告、固定教练','测评介绍（据配文）','成绩说明答对多少，但孩子怎样思考数学题？Cuemath的MathFit测评评估流利度、理解、应用和推理，不只看对错。55分钟与专家一对一，提供分数和详细报告，并介绍每次同一教练的个性化学习。目标不仅是成绩，还有思考和解题信心。点主页链接预约免费测评。'),
('DdKBwzLoEef','数学趣味挑战','用挑战任务和教练帮助介绍品牌，让学习体验成为产品植入理由。','让家庭达人体验一次分年级解题挑战','任务过程可说明导师的帮助方式；不假设活动规模或转化效果。','中层','KOL试课围绕一道真实难题，说明卡在哪里、老师怎样给提示。','MathFit挑战、教练引导','活动体验（据配文）','数学从没这么好玩！我完成MathFit活动的四项挑战、集齐印章，还发现了自己的思考方式。遇到难题时，教练帮助我换个思路。一直都在做数学，却像有趣的冒险而非作业。我还想再来。关注@cuemath_usa，寻找附近下一场挑战。'),
('DdEpJEJOZEw','作业与独立思考','从难题面前发懵到能解释解法，用生活应用连接一对一白板学习。','通过一个解题前后变化解释个性化支持','用具体任务说明独立思考，比概括性成果口号更容易核验。','中层','KOL记录试听前的困惑、老师给的提示和孩子自己的解释，避免承诺提分。','固定教练、互动白板、推理','学习体验（据配文）','以前我一看到难题就僵住。改变来自学会思考而非放弃。我和固定的Cuemath教练在互动白板上一对一，把难题一步步拆开。现在做应用题或与朋友分摊披萨账单都知道怎样思考。想了解数学优势？评论MATH，领取免费MathFit测评链接。'),
('DXXfcC_j1LP','作业与独立思考','用“AI给了答案，我却没懂”区分答案工具与培养思考的辅导。','用AI作业困惑说明真人教学的价值','可连接当前家长问题；观看量不能证明购买意愿。','中层','让老师示范追问“你为什么这样想”，观察孩子能否解释自己的解题过程。','独立思考、理解、免费课','体验推荐（据配文）','@cuemath #ad AI瞬间解出了题，我却一点没懂。这让我意识到：获得答案很容易，思考却不是。Cuemath让我自己想明白，这就是MathFit，不只是会解题，而是真正理解。试试免费课，点主页链接或评论Math，我会私信链接。'),
('DTfhsKvjhCO','学习成果与信心','用七年级加速数学班的具体目标承载家长推荐，再解释可视化一对一学习。','用真实学习任务说明孩子的信心变化','年级接近目标用户，但加速学习的说法应保留为品牌案例，不能许诺结果。','中层','先核对孩子年级及授权，再记录真实课前任务与课后解释，不保证提分。','一对一可视化、理解逻辑、免费试听','家长学习案例（据配文）','Aarya在学校进入加速数学课程。文案认为，七年级要提前学习，需要理解数学逻辑而非只记公式。Cuemath一对一可视化学习帮助她为高中作准备；文案称她能解超前年级的题、更有信心。想让初中孩子尝试？点主页链接预约免费一对一试听，或评论MATH。'),
('DTksakRjtPf','学习成果与信心','用四年级大班进度不适配的痛点，解释一对一导师的低压力支持。','用低年级家庭试课说明导师如何因材施教','四年级主题匹配Tomorise，但达人日常内容及美国受众质量仍需复核。','中层','筛选低年级亲子达人，围绕一件课堂难题讲清导师怎样调整提示与节奏。','一对一、低压力、好奇心、免费试听','家长体验推荐（据配文）','Cuemath把“我不会”变成“我自己解出来了”。如果四年级孩子在大班里觉得无聊或跟不上，他们需要导师，而不是再听一遍讲课。文案称，一对一环境鼓励好奇心、不催促跟进度，导师的关注让孩子更有信心，不再只背答案而开始思考。评论MATH获取免费试听链接。@cuemath，主页链接https://bit.ly/4aX0jqx。'),
]
EDITORIAL={row[0]:dict(zip(['topic','highlight','idea','learning','suggested_layer','action','selling_points','style','translation'],row[1:])) for row in CASE_ROWS}

def post_day(p):
    if p.get('published_precision')=='day':return date.fromisoformat(p['published_at'][:10])
    return datetime.fromisoformat(p['published_at'].replace('Z','+00:00')).astimezone(TZ).date()

def tier(n):
    if n is None:return NA
    return '未达Nano' if n<1000 else 'Nano' if n<10000 else 'Micro' if n<50000 else 'Mid-tier' if n<100000 else 'Macro' if n<1000000 else 'Mega'

def interactions(p):
    return p['likes']+p['comments'] if p.get('likes') is not None and p.get('comments') is not None else None

def er(p,base='views'):
    n=interactions(p);d=p.get(base)
    observed=p.get('metric_observed_on',{})
    if observed:
        dates=[observed.get(field,p.get('observed_on')) for field in ['likes','comments']]
        dates.append(p.get('followers_observed_on') if base=='followers' else observed.get(base,p.get('observed_on')))
        if len(set(dates))>1:return None
    return n/d*100 if n is not None and d is not None and d>0 else None

def normalized(data,edits=None):
    """One record per platform/post ID. Preserve raw data; honor legacy id edits."""
    edits=edits or {};lookup={}
    for original in sorted(data['posts'],key=lambda p:p.get('observed_on','')):
        p=copy.deepcopy(original);key=f"{p['platform']}:{p['id']}"
        p.update(edits.get(key,edits.get(p['id'],{})))
        editorial=EDITORIAL.get(p['id'],{})
        for field,value in editorial.items():p.setdefault(field,value)
        p.setdefault('topic',p.get('category','其他'));p.setdefault('highlight','当前资料仅支持内容描述；营销亮点待复核。')
        p['date']=post_day(p);p['key']=key;p['interactions']=interactions(p)
        p['er_views']=er(p);p['er_followers']=er(p,'followers');p['view_rate']=p.get('views')/p['followers']*100 if p.get('views') is not None and p.get('followers') and p['followers']>0 else None
        p['tier']=tier(p.get('followers'));p['source']='社媒官号' if p['scope']=='organic' else '达人合作'
        p['confirmed']=p.get('collaboration')==CONFIRMED
        lookup[key]=p
    return sorted(lookup.values(),key=lambda p:(p['date'],p['id']),reverse=True)

def period_bounds(month,cutoff,year=None):
    year=cutoff.year if year is None else year
    lo=date(year,month or 1,1)
    nominal=date(year,12,31) if month==0 else date(year,month,calendar.monthrange(year,month)[1])
    return lo,min(nominal,cutoff)

def within(ps,lo,hi):
    return [p for p in ps if lo<=p['date']<=hi]

def weeks(lo,hi):
    """LATAM natural-week algorithm; clipped to the selected calendar period."""
    day=lo-timedelta(days=lo.weekday());out=[]
    while day<=hi:
        sunday=day+timedelta(days=6);a,b=max(day,lo),min(sunday,hi)
        label=f'{day:%m/%d}–{sunday:%m/%d}'
        if (a,b)!=(day,sunday):label+=f'（统计{a:%m/%d}–{b:%m/%d}）'
        out.append((label,a,b,day));day+=timedelta(days=7)
    return out

def default_week(ps,options):
    if not options:return 0
    latest=max((p['date'] for p in ps),default=options[-1][2])
    return next((i for i,(_,lo,hi,_) in enumerate(options) if lo<=latest<=hi),len(options)-1)

def filter_posts(ps,brands=(),platform='全部',query='',category='全部',layer='全部',kind='全部'):
    def match(p):
        text=' '.join(str(p.get(x) or '') for x in ['title','summary','account','caption','cta','highlight'])
        return (not brands or p['brand'] in brands) and (platform=='全部' or p['platform']==platform) and (not query or query.casefold() in text.casefold()) and (category=='全部' or p['category']==category) and (layer=='全部' or p['layer']==layer) and (kind=='全部' or p['format']==kind)
    return [p for p in ps if match(p)]

def ranked(ps,metric,n=10):
    return sorted([p for p in ps if p.get(metric) is not None],key=lambda p:(p[metric],p['date'],p['key']),reverse=True)[:n]

def valid_url(url):
    if not isinstance(url,str):return False
    parsed=urlsplit(url)
    return parsed.scheme=='https' and bool(parsed.netloc) and not parsed.username and not parsed.password

def aggregate(ps):
    def values(k):return [p[k] for p in ps if p.get(k) is not None]
    vs,ins,ers=values('views'),values('interactions'),values('er_views')
    return dict(n=len(ps),views=sum(vs) if vs else None,mean_views=mean(vs) if vs else None,median_views=median(vs) if vs else None,interactions=sum(ins) if ins else None,mean_interactions=mean(ins) if ins else None,mean_er=mean(ers) if ers else None,n_views=len(vs),n_interactions=len(ins),n_er=len(ers))

def common(ps,field,n=2):
    return '、'.join(x for x,_ in Counter(p.get(field) for p in ps if p.get(field)).most_common(n)) or '待补充'

def pick_cases(ps,n=3,weekly=False,past=(),excluded=()):
    """Reuse LATAM diversity/frequency selection, never rank reports by views."""
    counts=Counter((p['brand'],p['topic']) for p in ps);prior={(p['brand'],p['topic']) for p in past}
    pool=sorted([p for p in ps if p.get('idea') and valid_url(p.get('url'))],key=lambda p:((p['brand'],p['topic']) not in prior if weekly else counts[(p['brand'],p['topic'])],p['key'] not in excluded,p['date']),reverse=True)
    result=[];brands=set();topics=set()
    for p in pool:
        if p['brand'] not in brands:
            result.append(p);brands.add(p['brand']);topics.add(p['topic'])
        if len(result)==n:return result
    for p in pool:
        if p['key'] not in {x['key'] for x in result} and p['topic'] not in topics:
            result.append(p);topics.add(p['topic'])
        if len(result)==n:break
    for p in pool:
        if len(result)>=min(n,2):break
        if p['key'] not in {x['key'] for x in result}:result.append(p)
    return result

def chinese_count(text):
    return len(re.findall(r'[\u3400-\u9fff]',text))

def build_brief(ps,past=(),weekly=False,scope='organic',excluded=()):
    if not ps:return dict(summary='本周期尚无已收录的可引用内容，无法判断竞品是否发布或调整策略。',highlights=[],ideas=[],words=0,empty=True)
    topics=common(ps,'topic');names=common(ps,'brand');cases=pick_cases(ps,2,weekly,past,excluded)
    if scope=='kol':
        summary=f'本期合作围绕{topics}，由{common(ps,"creator_category")}讲述学习需求。可研究家长角色如何解释导师帮助，再衔接课程体验。'
    else:summary=f'本期{names}的内容涉及{topics}，从具体问题解释学习价值。可关注问题、教学帮助与下一步行动如何衔接。'
    if weekly:
        prior={(p['brand'],p['topic']) for p in past}
        fresh=[p for p in cases if (p['brand'],p['topic']) not in prior]
        summary=f'本周样本涉及{topics}。'+('较前周收录样本出现不同选题表达，仍需连续观察才能判断是否形成栏目。' if past and fresh else '连续周数据不完整，暂不判断合作规模或内容策略是否改变。')
    highlights=[(p['brand'],p['highlight'],p['url']) for p in cases]
    ideas=list(dict.fromkeys(p['idea']+'：'+p['action'] for p in cases))[:2]
    def prose():return summary+''.join(b+s for b,s,u in highlights)+''.join(ideas)
    # Expand with the case's actual learning, never generic filler or unseen scenes.
    if chinese_count(prose())<150 and cases:ideas[0]+=' '+cases[0]['learning']
    if chinese_count(prose())<150 and cases:
        ideas[0]+=' 测试记录有效咨询、试听预约与到课；先验证目标年级家长能否理解课程帮助。'
    if chinese_count(prose())>250:
        ideas=list(dict.fromkeys(p['idea'] for p in cases))[:2]
        for i,p in enumerate(cases):
            if chinese_count(prose()+p['action'])<=250:ideas[i]+='：'+p['action']
    return dict(summary=summary,highlights=highlights,ideas=ideas,words=chinese_count(prose()),empty=False)

def monthly_scale(ps,brand_names,year=2026):
    rows=[]
    for month in range(1,13):
        for brand in brand_names:
            group=[p for p in ps if p['date'].year==year and p['date'].month==month and p['brand']==brand]
            authors={(p['platform'],p['account'].casefold()) for p in group}
            rows.append({'月份':f'{year}-{month:02d}','品牌':brand,'已收录达人数':len(authors),'已收录帖数':len(group),'确认合作帖':sum(p['confirmed'] for p in group),'疑似合作帖':sum(not p['confirmed'] for p in group),'覆盖':'部分样本' if group else '未收录，非无合作','等级分布':'、'.join(f'{t} {len({(p["platform"],p["account"]) for p in group if p["tier"]==t})}' for t in sorted({p['tier'] for p in group})) or NA,'类型分布':'、'.join(f'{t} {len({(p["platform"],p["account"].casefold()) for p in group if p.get("creator_category")==t})}' for t in sorted({p.get('creator_category','待核验') for p in group})) or NA})
    return rows
