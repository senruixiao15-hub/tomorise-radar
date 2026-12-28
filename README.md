# TomoRise Radar

正式看板：https://tomorise-radar.streamlit.app/  
维护仓库：https://github.com/senruixiao15-hub/tomorise-radar

## 2026-12-21 新增K12

当前监测5个品牌：Brighterly、Cuemath、eTutorWorld、Varsity Tutors、K12。页面结构、绿色VI、维度、周一维护与钉钉推送流程均沿用原版。

K12限定为 https://k12-school.com/ 的K12 School；官网条款自述运营主体Bright Track Corp.，提供K–12真人一对一Math及Reading/Writing。美国州标准、固定导师、课后AI摘要、月度导师反馈为官网主张，不当作实测教学成果；其K及10–12年级/SAT/ACT范围不能直接照搬到TomoRise Grades1–9。未与k12.com/Stride、k12onlineschools.com或American K12 School建立归属关系，相关同名账号不混入。

本次官网与平台核验截至2026-12-21：**确认官号0个，正式新增官号帖0条、KOL帖0条；保留1条Facebook域名关联候选原帖**。这表示尚无核验通过的入库记录，不表示品牌没有账号、发布或合作，也不表示90/365天初始化成功。官网无四平台直链；Facebook候选页（ID61592587299288）虽有指向LAND.K12-SCHOOL.COM的内容，但页面类别Grocery Store、About缺少主体关联，官方归属与原帖精确日期均未确认，维持C级，见社媒“候选及未找到账号”和数据更新核验记录。Instagram/YouTube/TikTok未确认账号，不猜Handle或填造粉丝。

Modash保留原四家账号与关键词，新增精确域名关键词k12-school.com；All time + Captions精确域名筛选显示0posts/0creators，仅代表供应商当前索引，非365天全量或实际无合作。候选原文、原帖、观测指标、排除同名依据及官网观察保存在data_update.json的annual_audit更新项。网站观察不冒充社媒帖子或已验证的北美家长偏好。

五品牌共用data.json + data_update.json，增量加载器新增支持brands按name合并，兼容旧增量无brands字段；品牌筛选提示按数据数量生成。原27条帖子、5位达人、账号与全部历史报告保留。后续K12核验通过的posts/creators复用现有字段，自动参与筛选、图表、报告和内容推荐；钉钉仅在当周存在可引用案例时择优纳入，不强行凑案例。历史周报及首图保持原发布版本；新首图须从当前品牌库动态取列。

## 2026-12-21 周更新

成功观测截止更新为2026-12-21，共27条真实帖子：18条官号、9条KOL（5确认、4疑似），5位合作达人。云端使用原有`data.json`加累计增量`data_update.json`，由`radar_store.py`核对版本后合并；本地`data.json`为相同的完整展开版本，加载器识别已展开文件并避免重复应用。新增9条官号内容及1条3月历史合作；10条旧帖更新Views，4个Instagram官号更新粉丝快照。新发现的Kara合作已由原帖赞助方、#ad及KARA10确认，按3月发布日期归档；不计作12月新合作。供应商受众估计提示质量疑点，暂不直接推荐合作。

旧赞评未能完整重新取得时保留历史时间；不将新Views与旧赞评拼接为当期ER。缺失字段继续N/A。已保存12月14–20日社媒/KOL周报、截至12月21日月报及完整Weekly Insights，云端可从历史报告下载；快照压缩包`tomorise-snapshots-2026-12-21.zip`包含`snapshots/`内更新前后文本/指标、变更清单及封面版本引用，原始封面保留在仓库基础数据中；本地另存完整前后JSON。原17条记录、封面和编辑接口保留。总览的品牌横向对照按用户要求删除，不恢复。

本批仍为Instagram定向样本和Modash年度线索回溯，其他平台逐帖更新未完成，非全平台/90天/365天全量；没有自动采集API。以下12月16日/18日说明为历史版本背景，当前数据数量及截止日期以应用内和`data.json`为准。

## 2026-12-18 整体优化

在原项目上增量修改，复用12月18日最新版LATAM本地源码的分区、自然周、精简报告及展开表格模式，保持TomoRise绿色VI。未修改LATAM项目，未引入其品牌、数据或营销建议。

- Overview七个板块，原真实封面参考库移至最底部；可切换精选/全部内容。
- Social Media合并账号目录，增加展开式内容/Highlight、表现图表与播放/互动/评论/ER榜。
- KOL保留合作证据、内容简介及Modash受众快照，区分达人/帖子数量，按2026年1–12月统计去重规模和类型/等级。
- Insights仅保留TOP5、达人研究对象、社媒Learning、TomoRise测试方向四个核心板块。
- 全页共享2026全年/月份、品牌、平台和关键词。默认上海当前月，帖子按真实发布日期归属；自然周默认该月最新有数据的一周。
- 月报左、周报右，仅Summary、Highlights、可测方向；有案例的报告正文150–250中文字、Summary至多两句。空周期明确无证据，不补造内容。

## 运行与模块

```sh
pip install -r requirements.txt
streamlit run tomorise_app.py
```

Community Cloud：main分支，入口`tomorise_app.py`，Python3.12。`radar_core.py`负责统一标准化和报告规则，`radar_ui.py`负责通用组件，`radar_pages.py`组织四页；原编辑/收藏/卡片/会话备份在入口保留。`data.json`包含真实封面，无需另上传assets。历史报告另存`report_archive.json`以便云端下载；原reports文件夹保留。

## 数据范围与统计口径

数据观测截止仍为**2026-12-16**，12月18日UI更新不冒充新采集。保留17条Instagram原帖：9条官号、8条KOL（4确认商业合作、4疑似），4位合作达人；另有4位Modash独立候选，不能计入竞品合作规模。2条历史Story不可回溯记录单列。四家竞品：Brighterly、Cuemath、eTutorWorld、Varsity Tutors。

KOL已借助登录Modash档案进行近一年定向回溯，尚非365天全量；官号也非90天全量。其他平台只有账号核验信息，无逐帖样本。来源不同、更新时间不同的指标不视作实时。未知数据N/A，不以0替代。月度规模表的0只表示台账未收录，不能认定实际无合作。

按平台+Post ID去重，共享标准化数据供表格、图表、榜单和洞察使用。ER-V=(Likes+Comments)/Views；ER-F=(Likes+Comments)/采集时Followers。Shares单列，Modash自有ER口径单列。相对爆款指数因90天同类基线不足不计算。累计播放为采集时累计值，不是本周期新增播放。全量覆盖率未知，有效样本分母明确展示。

内容分析目前仅依据Caption；未宣称完成视频、字幕或音频分析。报告由真实样本和人工复核过的案例规则动态生成，未接外部AI API；新案例需维护中文简介、Highlight、Learning和测试建议。未知案例仅标待核验，不自动编写剧情。

## 维护与持久化

`data.json`和代码由GitHub版本持久保存。更新需保留采集时间、原帖、合作证据、约数及历史值；成功观测才更新截止日期。数据文件mtime变动立即刷新缓存，也可在界面重新读取。

每周一09:00（Asia/Shanghai）的现有本聊天定时任务负责核查、复核与发布。没有自动采集API、付费API额度或全平台访问权限，不虚报自动抓取成功。

### 钉钉日报

每天北京时间 07:00 开始复核昨天的数据。10:00 由原工作流 `.github/workflows/tomorise-dingtalk-weekly.yml` 触发日报，保留原路径以避免双重排程。GitHub 可能排队。原看板周报和月报继续归档，不再定时发群。
使用当前仓库 DING_WEBHOOK_3、DING_SECRET_3。手动运行默认仅检查配置、日期和图片，禁止额外试发。每天按上海日期去重，GitHub 缓存丢失或发送结果不明时先核实群消息。
本地更新数据后执行 `python tomorise_daily.py --prepare review.json --preview preview.md`（Pillow 和中文字体）。再去掉 --prepare 和参数复查。保存并发布 report_archive.json、tomorise-daily-日期.json 和同名 PNG 及数据增量。未复核、内容不匹配、图片不可读时拦截发送，禁止沿用旧报告。
review.json 示例见 tomorise-daily-2026-12-27.json 内的 review 对象。day 为上海昨日，reviewed 仅人工复核后设 true。summary 写一句话，finding、action 对应真实案例。featured 是精选原帖的 platform:id 数组，details 为按此键组织的具体中文摘要，backfill 用于更早的补录，coverage 标明采集限制。只统计已确认达人合作。
ads 仅接受当日确有投放依据的条目，每条含 Meta 广告库数字 id、brand、observed_for、verified、category、title、summary，另可提供确切 started、ended 日期。新发现不代表新开，消失不代表结束。没有可信广告证据时用 ad_note 说明。

人工修正、收藏及测试结果是当前会话工作区，可导出/恢复JSON备份，兼容旧行动ID。Community Cloud临时磁盘不是持久数据库；多用户编辑需要另接持久服务。不要将个人测试、会话备份或密钥提交到公开仓库。

验收记录见`优化验收表.md`。本次开发前已完整备份原代码、数据、封面及报告。
