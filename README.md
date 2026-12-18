# ZenithProxy 启动器（非官方）

一个为 [ZenithProxy](https://github.com/rfresh2/ZenithProxy) 打造的 Windows 图形启动器，使用 Python + customtkinter 编写。
支持多实例、隐藏控制台窗口、离线/正版账号、登录指令、白名单管理、MC 版本切换、内置命令指南等；可打包成 exe 并附带 Java 做成便携整合包。

> **非官方项目**：与 ZenithProxy 作者 rfresh2、Mojang Studios、3c3u 或任何服务器均无关联。使用本工具产生的任何后果由使用者自行承担；请遵守目标服务器的规则。

## 功能

- **多实例**：左侧列表切换，实例统一存放在 `instances\`；启动时自动发现
- **添加实例**：扫描 `instances\` 添加（自动），或直接新建实例（自动生成目录、复制 jar/plugins/配置）
- **账号类型**：离线账号 / 正版账号（微软设备码登录）
- **登录指令**：自定义登录命令（如 `/login 密码`），留空 = 上线后不自动发送
- **目标服务器 + 端口**：可在界面修改
- **白名单管理**：添加/删除；正版名查 Mojang UUID，查不到按离线 UUID
- **控制台指令**：发送任意 ZenithProxy 指令（状态 / 帮助 / 重连 / 发送登录）
- **【命令】卡片**：内置 ZenithProxy 3.4.7 的 92 个内置命令与中文使用指南，支持分类筛选和关键词搜索（只读，不提供复制功能）
- **MC 版本切换**：选择 MC 版本后自动下载对应的 ZenithProxy.jar（走 GitHub 发布通道）
- **关闭只是隐藏**：代理在后台继续运行；`退出程序` 才真正停止
- 深色圆角界面、铜傀儡图标、任务栏图标

> **多开注意**：同时运行的多个实例必须使用不同游戏账号；同一个账号同时连接同一台服务器会被服务器互相踢下线，并可能让 ZenithProxy 刷出大量错误日志。启动器遇到“同账号 + 同目标服务器”时会弹窗提醒；日志刷屏时会限制界面显示量，避免应用卡死。异常退出后重新打开启动器，会自动结束残留的代理进程，避免端口仍被占用。

## 下载（整合包）

在 [Releases](../../releases) 里下载 `ZenithProxy.zip`（约 200 MB；GitHub 会去掉附件名里的中文，所以不是 `ZenithProxy启动器.zip`）。内含启动器 exe + 自带 Java 25 + ZenithProxy jar + 插件，解压后双击 `ZenithProxy启动器.exe` 即可，**不需要另外安装 Python 或 Java**。

首次使用步骤：

1. 解压整个压缩包到任意目录
2. 双击 `ZenithProxy启动器.exe`
3. 填写账号类型、离线账号（或正版模式）、登录指令（按目标服务器要求，可留空）、目标服务器/端口
4. 点“保存设置”
5. 点“白名单管理…”把你自己的 Minecraft 游戏账号加进白名单（否则连接代理会被踢，提示 no whitelist?）
6. 点“启动代理”，等日志出现 `Online`
7. Minecraft 多人游戏连接 `127.0.0.1:<监听端口>`（默认 25565）

详细步骤见整合包里的 `使用说明.txt`。

## 从源码运行

环境：Windows，Python 3.10+（开发用 3.12），Java 25。

```powershell
pip install -r requirements.txt
```

运行前需要准备：

- `launcher\ZenithProxy.jar`：ZenithProxy 官方发布的 jar（从 [官方 Releases](https://github.com/rfresh2/ZenithProxy/releases) 下载）
- 可选的 `plugins\OfflineAuthPlugin-1.0.1.jar`（离线认证用，来自 [ZenithProxyOfflineAuthPlugin](https://github.com/rfresh2/ZenithProxyOfflineAuthPlugin)）
- `config.json`：可以从 `config.example.json` 复制，或直接运行后由程序生成/在界面里保存
- `jdk\bin\java.exe`（可选）：包内自带的 Java；不提供时按 `JAVA_HOME` / `PATH` 查找系统 Java 25

```powershell
python launcher_gui.py
```

## 构建 exe

```powershell
pip install -r requirements-build.txt
build.bat
```

产物在 `dist\ZenithProxy启动器.exe`（PyInstaller onefile，无控制台窗口）。
整合包的完整制作流程：把 exe、`jdk\`、`launcher\`、`plugins\`、配置、图标和说明放在一起打包成 zip。

## 目录结构（运行目录）

```
launcher_gui.py       启动器源码
commands_guide.py     命令指南数据（随启动器打包）
icon.ico / icon.png   图标
config.example.json   配置模板（不含个人数据）
requirements.txt      运行依赖
requirements-build.txt 打包依赖
build.bat             打包脚本
jdk\                 自带 Java 25（仅整合包）
launcher\ZenithProxy.jar
plugins\              ZenithProxy 插件
instances\            额外的实例目录
config.json           实际配置（含账号/白名单，请勿提交）
```

## 安全与隐私

- `config.json` 保存账号、登录指令（**明文**）、白名单；ZenithProxy 的 `log/` 还可能把 `/login` 命令写进日志。
- 正版登录缓存 `mc_auth_cache.json` 包含令牌。
- 这些文件都在 `.gitignore` 中；**请勿提交或分享**。本仓库与 Release 整合包不包含任何人的账号、密码、白名单或登录缓存。

## 许可与第三方

- 本启动器源码：[GPL-3.0](LICENSE)。
- [ZenithProxy](https://github.com/rfresh2/ZenithProxy)：GPL-3.0。整合包内附带的是其官方发布的未修改 jar，遵循 GPL-3.0；许可证与第三方声明见 jar 内 `LICENSE` 与 `META-INF\`。
- [ZenithProxyOfflineAuthPlugin](https://github.com/rfresh2/ZenithProxyOfflineAuthPlugin)：版权归其作者所有。
- Eclipse Temurin JDK 25：GPLv2 + Classpath Exception，整合包自带；许可见 `jdk\legal\`。
- 界面图标为 Minecraft 铜傀儡渲染图（Minecraft 相关版权归 Mojang Studios 所有），仅用于粉丝向项目；如权利人要求会更换。
- Python 依赖：customtkinter（MIT）、darkdetect、packaging、PyInstaller（GPLv2 带 bootloader 例外）等。

## 致谢

- rfresh2 / [ZenithProxy](https://github.com/rfresh2/ZenithProxy)
- [customtkinter](https://github.com/TomSchimansky/CustomTkinter)
