# TomoRise Radar

正式看板：https://tomorise-radar.streamlit.app/  
维护仓库：https://github.com/senruixiao15-hub/tomorise-radar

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

每周一09:00（Asia/Shanghai）的现有本聊天定时任务负责核查、复核与发布；部署仓库本身不会建立后台调度。没有自动采集API、付费API额度或全平台访问权限，不虚报自动抓取成功。

人工修正、收藏及测试结果是当前会话工作区，可导出/恢复JSON备份，兼容旧行动ID。Community Cloud临时磁盘不是持久数据库；多用户编辑需要另接持久服务。不要将个人测试、会话备份或密钥提交到公开仓库。

验收记录见`优化验收表.md`。本次开发前已完整备份原代码、数据、封面及报告。
