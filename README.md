# 大星工作台社区插件目录

[浏览插件](https://duolexing.github.io/workbench-market/) · [下载签名目录](https://raw.githubusercontent.com/duolexing/workbench-market/gh-pages/catalog.json) · [提交 PR](https://github.com/duolexing/workbench-market/pulls) · [反馈问题](https://github.com/duolexing/workbench-market/issues)

工作台 2.0 默认在进入插件市场时核验最新目录。也可在「社区目录与开发者」导入下载的 catalog.json。开发者只需 Python 3.9+ 和 Git，安装插件的用户无需安装 Python。

## 第一个工具

假设 GitHub 用户名是 mylogin。在仓库根执行下列命令，将 mylogin 换成自己的小写用户名。

```sh
python3 registry.py new --id mylogin.title
python3 registry.py preview --id mylogin.title
python3 registry.py check
```

编辑 community/mylogin.title.json，把作者改为自己，设置名称、说明、分类和 limit。用两行样例「白色 纯棉 短袖」和「短袖 短袖」说明预期结果，第二行应提示重复词。preview 预览清单与权限，实际动作由工作台执行。新建分支提交这一个 JSON 文件，在 PR 中附示例和预期结果。不需要工作台源码、数据库或签名密钥。

| 动作 | 权限 | limit | 可用输入 |
| --- | --- | --- | --- |
| text.check | text.input | 1 到 500 | 按行输入标题 |
| text.count | text.input | 0 | 粘贴文案 |
| price.quote | numbers.input | 0 | 进价和毛利率，如 60 40 |
| images.inspect | images.metadata.selected | 0 | 文件选择器中选中图片的名称和尺寸 |

API 固定为 1。ID 为「作者.工具」，两段各 2 到 31 个小写英文字母、数字或短横线，首字符为字母。daxing 保留给官方。其他用户名暂需联系维护者。单文件上限 8192 字节，不允许重复键、额外字段、可执行脚本、URL 动作、RPC 或 DLL。更改规则必须提升三段数字版本号，不允许替换同版本内容。字段及长度以 registry.py 为准。

## PR 和发布

- PR 工作流用目标分支的校验器检查变更范围、作者命名空间、版本和权限差异。只接受 community 中普通文件。示例 sample.short-title 用于本地验证，线上使用发布者命名空间。人审确认作者身份、描述准确、输入最小化、示例可复现与内容授权。禁止通过插件 PR 修改工作流。仓库维护、撤回及作者转让走维护者审核流程。
- 维护者从已审核的 main 生成静态目录。签名密钥离线保存，日常 PR 校验无需签名权限。发布前检查来源、变更范围和撤回记录。合并 PR 后由维护者签发，未签名的内容不会进入工作台。
- 目录有效期 30 天，过期前须用更高序号续签。发布到 gh-pages 后回读 catalog.json 核验摘要。签名目录包含完整 JSON 工具，静态站单独保留按版本命名的文件。历史版本也可在 Git 中查看。
- 例行下架经维护者审核删除条目，旧版已安装用户仍可继续用。紧急撤回要把详情页的 64 位大写清单摘要追加到 revoked.json，保留以前的撤回项，再签发更高序号的目录。客户端下次成功刷新后阻止使用或回退到问题版本。离线客户端无法即时接收撤回。
- 反馈使用插件详情中的「反馈」或仓库 Issues。请带上插件 ID、版本、系统和脱敏复现步骤。不要上传真实图片、配置、密钥或登录信息。

### 离线验收

```sh
python3 registry.py check --root ../proposed --base . --author mylogin
python3 registry.py release --key "$MARKET_TEST_KEY_FILE" --revision "$(date +%s)" --origin "duolexing/workbench-market@$(git rev-parse HEAD)"
```

第二步只供拥有相应测试私钥的维护者执行，需 OpenSSL。导入 dist/catalog.json 后选择社区来源并安装。脱机目录未指定公开仓库时不生成外部链接。升级后验证回退与停用，确认宿主版本不变。
