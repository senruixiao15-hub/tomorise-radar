# Tomorise Radar

基于真实公开证据的北美在线教育竞品监测 Streamlit 预览。

## 运行

```sh
pip install -r requirements.txt
streamlit run tomorise_app.py
```

Community Cloud：main 分支，入口 `tomorise_app.py`，Python 3.12。
`data.json` 已包含封面，无需上传 assets 目录。项目不含 API Key。

## 已有数据与范围

2026-12-16 初始快照：4家品牌、17条账号登记、11条 Instagram 真实原帖，其中9条官号原创、2条已披露商业合作。另有4位 Modash 公开目录候选达人，不能视作竞品合作达人。

这是定向抽样，尚未完成90天社媒和365天达人全量回溯。其他平台目前只有账号核验信息，没有逐帖样本。缺失数据保留 N/A。部分播放和粉丝为公开页面舍入值。内容分析当前仅依据 Caption，未宣称已分析完整视频、字幕或音频。

互动率分开展示：ER-V=(Likes+Comments)/Views；ER-F=(Likes+Comments)/采集时Followers。跨平台统一分子，不含Shares。Modash自有ER口径单独标注。相对爆款指数因同账号同类90天基线不足，暂不计算。

## 数据维护与持久化

`data.json` 是版本化公开源数据，随 GitHub 提交永久保留；不要提交密钥、个人测试或会话备份。初版没有收费API或后台抓取服务。每周一09:00（Asia/Shanghai）的本聊天定时任务负责公开来源核查、数据更新、证据复核与发布；自动任务配置独立于 Streamlit 页面，单靠部署本仓库不会建立调度。

更新时逐条保留采集时间、原帖链接、近似标记和合作证据；同平台按帖子ID去重。失败时记录原因并保留上次值，不把失败标成成功，不把品牌提及当成付费合作。只有成功获得新观测才能更新相应快照日期。`meta.update_history` 记录更新批次，历史数据应留存于仓库快照。

人工分类、收藏和行动结果目前属于浏览器会话工作区；可导出/导入 JSON 备份。Community Cloud临时磁盘不作为持久数据库。多用户持久化编辑与API全量采集仍需后续连接数据库和授权服务。

## 预览功能

- Overview / Social Media / KOL / Insights 原生四页导航
- 品牌、平台、时间与搜索联动；真实封面、原帖、逐帖表与CSV
- 内容层级对比、播放/互动榜、达人档案和公开Modash候选
- 关联原帖的 Finding → Evidence → Why → Learning → Action
- 当前洞察导出、人工修正、收藏和行动测试记录及会话备份

第一版洞察是有证据链接的模板化观察，新增数据不会自动获得新的AI解释；每周更新需复核并编写新洞察。样本量不足时不外推北美总体偏好或实际转化。
