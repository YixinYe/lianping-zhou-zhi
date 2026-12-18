# 《连平州志》网页阅读版

此目录存放用于 GitHub Pages 的页面模板和构建程序，不改变书稿。

## 本地预览

需要 Python 3 和 Pandoc。仓库根目录运行：

```sh
python3 website/build.py --out /tmp/lianping-pages
python3 -m http.server 8000 --directory /tmp/lianping-pages
```

打开 `http://localhost:8000`。也可以直接打开生成目录的 `index.html`。预览版不设公开站点链接并标记不收录。

## 发布

先确认真实仓库和 GitHub Pages 网址；确认 Release 已包含完整下载附件。构建时同时传入真实网址，例如：

```sh
python3 website/build.py --out /tmp/lianping-pages-release \
  --base "https://OWNER.github.io/REPOSITORY/" \
  --repository "https://github.com/OWNER/REPOSITORY"
```

将生成目录作为 Pages 静态站点发布。公开构建会生成唯一页面标题、描述、canonical 和 sitemap；源码不自动触发发布。生成目录包含 `.nojekyll`。站点与下载附件的访问权限仍由 GitHub 设置决定。发布后核验目录、章节、书影、实际下载及 sitemap 链接。

## 更新

编辑 `annotated-edition/md/章节/` 和对应 `annotated-edition/md/原图/` 后重建；章节地址由文件名前的序号确定，勿随意重排已发布的序号。
