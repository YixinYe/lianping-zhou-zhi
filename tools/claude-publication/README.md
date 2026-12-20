# Muse 版发布流程

与 GPT 版发布流程（tools/gpt-publication）对应、互不干扰：推 `publish/claude-v*` 分支并改 `request.json` 触发 GitHub Actions，用仓库临时令牌应用编辑补丁、重建网页、生成分卷与合订 PDF 及 Markdown 压缩包，写 `release-ready/claude-<tag>` 分支并发 Release；核验后 main 快进。不用个人令牌。
