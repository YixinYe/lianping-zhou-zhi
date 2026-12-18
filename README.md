# 连平州志（雍正本）：原书影像、AI 白话译注与 PDF 下载

《连平州志》（繁体《連平州志》）是记载今广东省河源市连平县历史的清代地方志，由卢廷俊重修，颜希圣、何深纂修，全书十卷。本仓库归档原书影像与参考资料，并分别收录不同 AI 模型整理的白话译注。各版独立保留，不合并成一个定本，便于回看原文、比较断句和译法。

## 选择译本

| 版本 | 在线阅读 | Markdown | PDF | 状态 |
| --- | --- | --- | --- | --- |
| **[GPT 版](GPT/README.md)** | [网页阅读](https://yixinye.github.io/lianping-zhou-zhi/) | [分章目录](GPT/md/README.md) · [合订本](GPT/md/连平州志译注-合订本.md) | [分章目录](GPT/pdf/README.md) · [合订本下载](GPT/pdf/合订本/README.md) | 已收录，全十卷 |
| **[Muse 版](Claude/README.md)** | [网页阅读](https://yixinye.github.io/lianping-zhou-zhi/claude/) | [分章目录](Claude/md/README.md) · [合订本](Claude/md/连平州志译注-合订本.md) | [分章目录](Claude/pdf/README.md) · [合订本下载](Claude/pdf/合订本/README.md) | 已收录，全十卷 |

两套译本都有独立的网页阅读入口：GPT 版在站点根路径，Muse 版在 [`claude/`](https://yixinye.github.io/lianping-zhou-zhi/claude/) 子路径，互不覆盖。

## 原书影像与参考资料

[原始参考文件与下载](sources/README.md)包括雍正刻本、1980 年油印对校本和补叶所据的《故宫珍本丛刊》第188册。大文件随 [GitHub Releases](https://github.com/YixinYe/lianping-zhou-zhi/releases) 提供完整原件；各译本具体采用哪些资料，以该版说明为准。

雍正刻本卷末《附刻捐梓姓氏》记载，书稿约于 1730 年定稿，1731 年春筹刻，1732 年冬刊刻告竣。资料目录沿用来源平台和馆藏题名，不把定稿时间与刻成时间混为一谈。

## 从哪里读起

- **连平如何设州**：读 GPT 版[《建置》](https://yixinye.github.io/lianping-zhou-zhi/chapter/017/)，看设治初议与两道谕旨。
- **旧州城是什么样**：查看 GPT 版[《州城全图》](https://yixinye.github.io/lianping-zhou-zhi/chapter/010/)，对照城门、学宫与山水。
- **怎样核对不同译法**：先找同一卷次、篇名与原书叶码，再对照各版的原文、译文和注释；各版本的分章及合订版式页码不作为跨版本引用依据。

## 收录结构和勘误

原始参考集中放在 `sources/`。每个 AI 译本各用一个独立目录，采用同样的 [译本目录结构](VERSION-STRUCTURE.md)，分别存放 Markdown、PDF、分章文件与合订本。

欢迎通过 Issues 提交勘误。请说明**译本名称、卷次、篇名、原书叶码**，并尽量附上书影或读法依据。第三方影像的出处及权利标识以各来源页为准。
