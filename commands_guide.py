# -*- coding: utf-8 -*-
"""ZenithProxy 内置命令参考数据（由本机 ZenithProxy 3.4.7 的内置 help 整理）。"""

GUIDE_VERSION = "ZenithProxy 3.4.7 · MC 1.21.11 · 92 个内置命令"

GUIDE_INTRO = "【怎么用】\n1) 启动器底部输入框可直接发送 ZenithProxy 命令；命令只发给当前选中的实例，并且代理需已启动。\n2) 在 Minecraft 聊天中默认用 ! 前缀（例如 !status）；斜杠命令默认也可用，可在 commandConfig 中调整。\n3) 先输入 help 看总览，help <命令> 看单个命令；下方按 Core / Info / Manage / Module 分类整理了全部 92 个内置命令。\n4) <尖括号> 为必填参数，on/off 是开关，add/del 表示添加/删除；别名以 / 分隔；1 tick = 50ms。\n5) 部分命令仅账号所有者或旁观者可用；会移动 bot、改背包/朝向或自动执行动作的命令，请先确认风险。\n6) 配置类命令执行后会自动保存到当前实例的 config.json。本指南来自 ZenithProxy 3.4.7 (MC 1.21.11) 的内置 help，不包含插件额外添加的命令。"

CATEGORY_ORDER = [
  "Core",
  "Info",
  "Manage",
  "Module"
]

CATEGORY_TITLES = {
  "Core": "核心",
  "Info": "信息",
  "Manage": "管理",
  "Module": "模块"
}

COMMANDS = [
  {
    "name": "connect",
    "aliases": [
      "c"
    ],
    "category": "Core",
    "summary": "连接到目标 MC 服务器；目标地址/端口由 server 命令或启动器设置决定。",
    "usage": [
      "connect"
    ]
  },
  {
    "name": "disconnect",
    "aliases": [
      "dc"
    ],
    "category": "Core",
    "summary": "断开与目标 MC 服务器的连接。",
    "usage": [
      "disconnect"
    ]
  },
  {
    "name": "help",
    "aliases": [
      "h"
    ],
    "category": "Core",
    "summary": "显示 ZenithProxy 命令列表；help <命令> 看具体用法，help <分类> 看分类。",
    "usage": [
      "help",
      "help <category>",
      "help <command>"
    ]
  },
  {
    "name": "spectator",
    "aliases": [],
    "category": "Core",
    "summary": "配置旁观模式：旁观白名单、代表实体、旁观聊天、玩家镜头和完整命令权限等。",
    "usage": [
      "spectator on/off",
      "spectator whitelist add/del <player>",
      "spectator whitelist addAll <player 1>,<player 2>...",
      "spectator whitelist list",
      "spectator whitelist clear",
      "spectator entity list",
      "spectator entity <entity>",
      "spectator chat on/off",
      "spectator playerCamOnJoin on/off",
      "spectator fullCommands on/off",
      "spectator fullCommands slashCommands on/off",
      "spectator fullCommands requireRegularWhitelist on/off"
    ]
  },
  {
    "name": "status",
    "aliases": [
      "s"
    ],
    "category": "Core",
    "summary": "查看代理、游戏内玩家和模块的当前状态；status modules 列出模块状态。",
    "usage": [
      "status",
      "status modules"
    ]
  },
  {
    "name": "update",
    "aliases": [
      "restart",
      "reboot"
    ],
    "category": "Core",
    "summary": "重启 ZenithProxy，并在 autoUpdate 开启时检查/应用更新。",
    "usage": [
      "update"
    ]
  },
  {
    "name": "whitelist",
    "aliases": [
      "wl"
    ],
    "category": "Core",
    "summary": "管理允许登录本地代理的玩家白名单（可控制账号并旁观）；可自动加入当前登录的 Zenith 账号，也管理黑名单。",
    "usage": [
      "whitelist add/del <player>",
      "whitelist addAll <player 1>,<player 2>...",
      "whitelist list",
      "whitelist clear",
      "whitelist autoAddZenithAccount on/off",
      "whitelist blacklist add/del <player>",
      "whitelist blacklist clear"
    ]
  },
  {
    "name": "connectionTest",
    "aliases": [],
    "category": "Info",
    "summary": "测试本代理或指定的 MC 服务器能否从公网访问，可用来检查端口映射/暴露情况。",
    "usage": [
      "connectionTest",
      "connectionTest <address>",
      "connectionTest testOnStart on/off"
    ]
  },
  {
    "name": "discordNotifications",
    "aliases": [
      "alerts",
      "notifications"
    ],
    "category": "Info",
    "summary": "配置 Discord 通知：玩家/代理连接、死亡等事件。",
    "usage": [
      "discordNotifications role set <roleId>",
      "discordNotifications role reset",
      "discordNotifications connect mention on/off",
      "discordNotifications online mention on/off",
      "discordNotifications disconnect mention on/off",
      "discordNotifications startQueue mention on/off",
      "discordNotifications death mention on/off",
      "discordNotifications serverRestart mention on/off",
      "discordNotifications loginFailed mention on/off",
      "discordNotifications clientConnect mention on/off",
      "discordNotifications clientDisconnect mention on/off",
      "discordNotifications spectatorConnect mention on/off",
      "discordNotifications spectatorDisconnect mention on/off",
      "discordNotifications nonWhitelistedConnect mention on/off",
      "discordNotifications mcVersionMismatchWarning on/off"
    ]
  },
  {
    "name": "inventory",
    "aliases": [
      "inv"
    ],
    "category": "Info",
    "summary": "查看并操作玩家背包/容器：点击、拿取、放入、交换、丢弃等。",
    "usage": [
      "inventory",
      "inventory show",
      "inventory hold <slot>",
      "inventory swap <from> <to>",
      "inventory drop <slot>",
      "inventory drop stack <slot>",
      "inventory close",
      "inventory withdraw",
      "inventory deposit",
      "inventory click <left/right> <slot>",
      "inventory button <buttonId>",
      "inventory actionDelayTicks <ticks>",
      "inventory ncpStrict on/off",
      "inventory autoCloseOpenContainers on/off",
      "inventory autoCloseOpenContainers delaySeconds <seconds>"
    ]
  },
  {
    "name": "license",
    "aliases": [],
    "category": "Info",
    "summary": "显示软件许可证与法律信息。",
    "usage": [
      "license"
    ]
  },
  {
    "name": "map",
    "aliases": [],
    "category": "Info",
    "summary": "生成并渲染地图图片；需要的地图 ID 必须在当前会话内已缓存。",
    "usage": [
      "map render <mapId>",
      "map render all",
      "map generate",
      "map generate align",
      "map generate <viewDistance>"
    ]
  },
  {
    "name": "playtime",
    "aliases": [
      "pt"
    ],
    "category": "Info",
    "summary": "通过 api.2b2t.vc 查询玩家在 2b2t 的游玩时长。",
    "usage": [
      "playtime <playerName>"
    ]
  },
  {
    "name": "prio",
    "aliases": [],
    "category": "Info",
    "summary": "配置 2b2t 优先队列状态的提醒。",
    "usage": [
      "prio mentions on/off"
    ]
  },
  {
    "name": "queueStatus",
    "aliases": [
      "queue",
      "q"
    ],
    "category": "Info",
    "summary": "查询 2b2t 当前排队人数与预计等待时间。",
    "usage": [
      "queueStatus",
      "queueStatus refresh",
      "queueStatus refresh interval <minutes>",
      "queueStatus refresh eta on/off",
      "queueStatus refresh whileNotOn2b2t on/off"
    ]
  },
  {
    "name": "queueWarning",
    "aliases": [],
    "category": "Info",
    "summary": "设置 2b2t 排队位置的提醒（位置和可选的 @ 提及）。",
    "usage": [
      "queueWarning on/off",
      "queueWarning list",
      "queueWarning clear",
      "queueWarning add <position>",
      "queueWarning add <position> mention",
      "queueWarning del <position>"
    ]
  },
  {
    "name": "raycast",
    "aliases": [],
    "category": "Info",
    "summary": "调试命令：显示玩家当前视线所指的方块或实体。",
    "usage": [
      "raycast"
    ]
  },
  {
    "name": "seen",
    "aliases": [
      "firstseen",
      "lastseen"
    ],
    "category": "Info",
    "summary": "通过 api.2b2t.vc 查询玩家在 2b2t 的首次/最近出现时间。",
    "usage": [
      "seen <playerName>"
    ]
  },
  {
    "name": "stats",
    "aliases": [],
    "category": "Info",
    "summary": "通过 api.2b2t.vc 查询玩家在 2b2t 的统计数据。",
    "usage": [
      "stats <playerName>"
    ]
  },
  {
    "name": "tablist",
    "aliases": [
      "tab"
    ],
    "category": "Info",
    "summary": "打印当前 MC 服务器的玩家列表。",
    "usage": [
      "tablist",
      "tablist header"
    ]
  },
  {
    "name": "waypoints",
    "aliases": [],
    "category": "Info",
    "summary": "保存和管理路径点；路径点可以作为寻路目标（如 pathfinder goto <waypointId>）。",
    "usage": [
      "waypoints add <id> <x> <y> <z>",
      "waypoints add <id> <dimension> <x> <y> <z>",
      "waypoints del <id>",
      "waypoints clear",
      "waypoints list"
    ]
  },
  {
    "name": "auth",
    "aliases": [],
    "category": "Manage",
    "summary": "管理游戏账号登录：登录方式（deviceCode/emailAndPassword/prism）、凭据、浏览器登录、聊天签名、刷新间隔等。",
    "usage": [
      "auth clear",
      "auth attempts <int>",
      "auth alwaysRefreshOnLogin on/off",
      "auth type <deviceCode/emailAndPassword/prism>",
      "auth email <email>",
      "auth password <password>",
      "auth mention on/off",
      "auth openBrowser on/off",
      "auth maxRefreshIntervalMins <minutes>",
      "auth useClientConnectionProxy on/off",
      "auth chatSigning on/off",
      "auth chatSigning force on/off",
      "auth chatSigning commands on/off"
    ]
  },
  {
    "name": "autoUpdate",
    "aliases": [],
    "category": "Manage",
    "summary": "配置自动更新检查；连接期间不会立即应用，发现更新后在下次断开 30 秒后或离线时应用。",
    "usage": [
      "autoUpdate on/off",
      "autoUpdate launcher on/off"
    ]
  },
  {
    "name": "channel",
    "aliases": [
      "release",
      "releaseChannel"
    ],
    "category": "Manage",
    "summary": "配置自动更新的发布通道（java/linux 平台 + MC 协议版本）。",
    "usage": [
      "channel list",
      "channel set <platform> <minecraft version>"
    ]
  },
  {
    "name": "chatRelay",
    "aliases": [],
    "category": "Manage",
    "summary": "配置 Discord 聊天中继：频道、连接/死亡/服务器/公共聊天/悄悄话、忽略正则等。",
    "usage": [
      "chatRelay on/off",
      "chatRelay channel <channelId>",
      "chatRelay connectionMessages on/off",
      "chatRelay whispers on/off",
      "chatRelay publicChat on/off",
      "chatRelay deathMessages on/off",
      "chatRelay serverMessages on/off",
      "chatRelay whisperMentions on/off",
      "chatRelay nameMentions on/off",
      "chatRelay mentionsWhileConnected on/off",
      "chatRelay ignoreQueue on/off",
      "chatRelay sendMessages on/off",
      "chatRelay ignoreRegex add <regex>",
      "chatRelay ignoreRegex del <index>",
      "chatRelay ignoreRegex list",
      "chatRelay ignoreRegex clear"
    ]
  },
  {
    "name": "chatSchema",
    "aliases": [],
    "category": "Manage",
    "summary": "配置公共聊天和悄悄话的解析格式；不同服务器聊天格式不同，聊天中继等功能依赖它。",
    "usage": [
      "chatSchema set <publicChat/whisperInbound/whisperOutbound> <serverAddress> <schema>",
      "chatSchema preset <serverAddress> <2b2t/essentials>",
      "chatSchema del <serverAddress>",
      "chatSchema list"
    ]
  },
  {
    "name": "clientConnection",
    "aliases": [],
    "category": "Manage",
    "summary": "管理 ZenithProxy 连接目标 MC 服务器时的连接参数。",
    "usage": [
      "clientConnection autoConnect on/off",
      "clientConnection proxy on/off",
      "clientConnection proxy type <type>",
      "clientConnection proxy host <host>",
      "clientConnection proxy port <port>",
      "clientConnection proxy user <user>",
      "clientConnection proxy password <password>",
      "clientConnection proxy auth clear",
      "clientConnection bindAddress <address>",
      "clientConnection timeout on/off",
      "clientConnection timeout <seconds>",
      "clientConnection ping packetInterval <seconds>",
      "clientConnection keepAlive mode <passthrough/independent>",
      "clientConnection keepAlive queueTimeout <ms>"
    ]
  },
  {
    "name": "commandConfig",
    "aliases": [],
    "category": "Manage",
    "summary": "配置命令前缀和游戏内命令设置：游戏内前缀（默认 !）、斜杠命令、命令建议、白名单玩家能否使用账号所有者命令。",
    "usage": [
      "commandConfig discord prefix <string>",
      "commandConfig ingame on/off",
      "commandConfig ingame slashCommands on/off",
      "commandConfig ingame slashCommands replaceServerCommands on/off",
      "commandConfig ingame slashCommands suggestions on/off",
      "commandConfig ingame prefix <string>",
      "commandConfig ingame allowWhitelistedToUseAccountOwnerCommands on/off"
    ]
  },
  {
    "name": "database",
    "aliases": [
      "db"
    ],
    "category": "Manage",
    "summary": "数据库模块配置（默认关闭，供 api.2b2t.vc 使用，普通用户一般不需要）。",
    "usage": [
      "database on/off",
      "database host <host>",
      "database port <port>",
      "database username <username>",
      "database password <password>",
      "database redis address <address>",
      "database redis username <username>",
      "database redis password <password>",
      "database queueWait on/off",
      "database queueLength on/off",
      "database publicChat on/off",
      "database joinLeave on/off",
      "database deathMessages on/off",
      "database restarts on/off",
      "database playerCount on/off",
      "database tablist on/off",
      "database playtime on/off",
      "database time on/off"
    ]
  },
  {
    "name": "debug",
    "aliases": [],
    "category": "Manage",
    "summary": "调试设置（例如数据包日志、缓存同步）；用于开发或排查问题。",
    "usage": [
      "debug sync inventory",
      "debug sync chunks",
      "debug clearEffects",
      "debug packetLog on/off",
      "debug packetLog client on/off",
      "debug packetLog server on/off",
      "debug packetLog filter <string>",
      "debug kickDisconnect on/off",
      "debug dc",
      "debug debugLogs on/off",
      "debug chunkCacheFullbright on/off",
      "debug defaultClientRenderDistance <int>",
      "debug lockFile on/off",
      "debug uploadLog",
      "debug uploadDebugLog",
      "debug uploadLauncherLog",
      "debug passthroughResourcePacks on/off"
    ]
  },
  {
    "name": "deprecationWarning",
    "aliases": [],
    "category": "Manage",
    "summary": "配置 ZenithProxy 的弃用警告提示。",
    "usage": [
      "deprecationWarning on/off"
    ]
  },
  {
    "name": "discord",
    "aliases": [],
    "category": "Manage",
    "summary": "管理 Discord bot 配置：token、频道、角色、昵称/头像/状态等；聊天中继用 chatRelay。",
    "usage": [
      "discord on/off",
      "discord channel <channel ID>",
      "discord token <token>",
      "discord role <role ID>",
      "discord relayChannel <channelId>",
      "discord manageProfileImage on/off",
      "discord manageNickname on/off",
      "discord manageDescription on/off",
      "discord managePresence on/off",
      "discord showNonWhitelistIP on/off",
      "discord ignoreOtherBots on/off"
    ]
  },
  {
    "name": "displayCoords",
    "aliases": [
      "coords"
    ],
    "category": "Manage",
    "summary": "配置 Discord 消息是否显示坐标（仅账号所有者可用）。",
    "usage": [
      "displayCoords on/off"
    ]
  },
  {
    "name": "entityToggle",
    "aliases": [
      "etoggle"
    ],
    "category": "Manage",
    "summary": "切换旁观实体的显示/隐藏（仅旁观者可用）。",
    "usage": [
      "entityToggle"
    ]
  },
  {
    "name": "friend",
    "aliases": [
      "f"
    ],
    "category": "Manage",
    "summary": "管理好友列表；好友会影响 VisualRange、KillAura、AutoDisconnect 等模块的行为。",
    "usage": [
      "friend add/del <player>",
      "friend addAll <player 1>,<player 2>...",
      "friend list",
      "friend clear"
    ]
  },
  {
    "name": "jvmArgs",
    "aliases": [],
    "category": "Manage",
    "summary": "配置启动器启动 ZenithProxy 时使用的 JVM 参数（例如用 -Xmx 改内存上限）。",
    "usage": [
      "jvmArgs reset",
      "jvmArgs get",
      "jvmArgs setXmx <megabytes>",
      "jvmArgs set <args>"
    ]
  },
  {
    "name": "kick",
    "aliases": [],
    "category": "Manage",
    "summary": "踢出全部玩家或指定玩家（仅账号所有者可用）。",
    "usage": [
      "kick",
      "kick <player>"
    ]
  },
  {
    "name": "playerCam",
    "aliases": [],
    "category": "Manage",
    "summary": "切换旁观者的玩家镜头/实体镜头（仅旁观者可用）。",
    "usage": [
      "playerCam"
    ]
  },
  {
    "name": "plugins",
    "aliases": [
      "plugin"
    ],
    "category": "Manage",
    "summary": "[BETA] 插件管理器；插件是用户扩展，仅 java 发布通道支持。",
    "usage": [
      "plugins on/off",
      "plugins list",
      "plugins download <url>",
      "plugins remove <pluginId>"
    ]
  },
  {
    "name": "reconnect",
    "aliases": [],
    "category": "Manage",
    "summary": "断开并重新连接目标服务器；在 2b2t 上可用来做队列重排/queue skip。",
    "usage": [
      "reconnect"
    ]
  },
  {
    "name": "server",
    "aliases": [],
    "category": "Manage",
    "summary": "设置 ZenithProxy 连接的目标 MC 服务器地址和端口。",
    "usage": [
      "server <IP>",
      "server <IP> <port>"
    ]
  },
  {
    "name": "serverConnection",
    "aliases": [],
    "category": "Manage",
    "summary": "配置本地代理监听：proxyIP、端口、UPnP、ping、超时、自动连接、聊天签名模式等。",
    "usage": [
      "serverConnection proxyIP <ip>",
      "serverConnection port <port>",
      "serverConnection upnp on/off",
      "serverConnection ping on/off",
      "serverConnection ping onlinePlayers on/off",
      "serverConnection ping onlinePlayerCount on/off",
      "serverConnection ping maxPlayers <int>",
      "serverConnection ping lanBroadcast on/off",
      "serverConnection ping log on/off",
      "serverConnection enforceMatchingConnectingAddress on/off",
      "serverConnection timeout on/off",
      "serverConnection timeout <seconds>",
      "serverConnection autoConnectOnLogin on/off",
      "serverConnection updateServerIcon on/off",
      "serverConnection chatSigning mode <disguised/passthrough/system>",
      "serverConnection preferLoginAsController on/off"
    ]
  },
  {
    "name": "shutdown",
    "aliases": [
      "exit"
    ],
    "category": "Manage",
    "summary": "关闭 ZenithProxy，并阻止启动器自动重启。",
    "usage": [
      "shutdown"
    ]
  },
  {
    "name": "spectatorEntity",
    "aliases": [
      "e"
    ],
    "category": "Manage",
    "summary": "更改当前旁观实体（仅旁观者可用）。",
    "usage": [
      "spectatorEntity",
      "spectatorEntity <entity>"
    ]
  },
  {
    "name": "terminal",
    "aliases": [],
    "category": "Manage",
    "summary": "配置 ZenithProxy 交互终端；这些子命令只在终端中可用。",
    "usage": [
      "terminal autoCompletions on/off",
      "terminal logToDiscord on/off",
      "terminal logChatMessages on/off",
      "terminal logOnlyQueuePositionUpdates on/off"
    ]
  },
  {
    "name": "theme",
    "aliases": [
      "color"
    ],
    "category": "Manage",
    "summary": "更改 ZenithProxy 消息/提示的颜色主题。",
    "usage": [
      "theme list",
      "theme primary <color>",
      "theme success <color>",
      "theme error <color>",
      "theme inQueue <color>"
    ]
  },
  {
    "name": "transfer",
    "aliases": [],
    "category": "Manage",
    "summary": "把当前连接的玩家转移到指定 MC 服务器；不指定玩家则转移全部。",
    "usage": [
      "transfer <address>",
      "transfer <address> <playerName>",
      "transfer <address> <port>",
      "transfer <address> <port> <playerName>"
    ]
  },
  {
    "name": "unsupported",
    "aliases": [],
    "category": "Manage",
    "summary": "有严重安全/兼容风险的未支持设置；不熟悉请勿修改。",
    "usage": [
      "unsupported whitelist on/off",
      "unsupported spectatorWhitelist on/off",
      "unsupported allowOfflinePlayers on/off",
      "unsupported auth type offline",
      "unsupported auth offlineUsername <username>"
    ]
  },
  {
    "name": "actionLimiter",
    "aliases": [
      "al"
    ],
    "category": "Module",
    "summary": "限制玩家控制 bot 的操作：移动范围、背包、破坏/交互、末影箱、使用物品、聊天、服务器命令、重生，以及物品黑名单。",
    "usage": [
      "actionLimiter on/off",
      "actionLimiter allowMovement on/off",
      "actionLimiter movementDistance <distance>",
      "actionLimiter movementHome <x> <z>",
      "actionLimiter movementMinY <y>",
      "actionLimiter allowInventory on/off",
      "actionLimiter allowBlockBreaking on/off",
      "actionLimiter allowInteract on/off",
      "actionLimiter allowEnderChest on/off",
      "actionLimiter allowUseItem on/off",
      "actionLimiter allowBookSigning on/off",
      "actionLimiter allowChat on/off",
      "actionLimiter allowServerCommands on/off",
      "actionLimiter allowRespawn on/off",
      "actionLimiter itemsBlacklist on/off",
      "actionLimiter itemsBlacklist add/del <item>",
      "actionLimiter itemsBlacklist addAll <item 1>,<item 2>...",
      "actionLimiter itemsBlacklist clear",
      "actionLimiter itemsBlacklist list"
    ]
  },
  {
    "name": "activeHours",
    "aliases": [],
    "category": "Module",
    "summary": "设置 ZenithProxy 自动连接的时间段；默认利用 2b2t 排队 ETA 来计算连接时间。",
    "usage": [
      "activeHours on/off",
      "activeHours timezone <timezone ID>",
      "activeHours add/del <time>",
      "activeHours status",
      "activeHours whilePlayerConnected on/off",
      "activeHours queueEtaCalc on/off",
      "activeHours fullSessionUntilNextDisconnect on/off"
    ]
  },
  {
    "name": "antiAFK",
    "aliases": [
      "afk"
    ],
    "category": "Module",
    "summary": "防挂机模块：默认每 20 秒走 8 格、每 15 秒转视角、每 150 秒挥手；可另开跳跃/潜行。",
    "usage": [
      "antiAFK on/off",
      "antiAFK rotate on/off",
      "antiAFK rotate delay <ticks>",
      "antiAFK swing on/off",
      "antiAFK swing delay <ticks>",
      "antiAFK walk on/off",
      "antiAFK walk delay <ticks>",
      "antiAFK safeWalk on/off",
      "antiAFK walkDistance <ticks>",
      "antiAFK jump on/off",
      "antiAFK jump onlyInWater on/off",
      "antiAFK jump delay <ticks>",
      "antiAFK sneak on/off",
      "antiAFK sneak delay <ticks>"
    ]
  },
  {
    "name": "antiKick",
    "aliases": [],
    "category": "Module",
    "summary": "控制代理的玩家若长时间不移动/钓鱼/挥手，就把他踢出；可设置分钟阈值与最小行走距离。",
    "usage": [
      "antiKick on/off",
      "antiKick playerInactivityKickMins <minutes>",
      "antiKick minWalkDistance <blocks>"
    ]
  },
  {
    "name": "antiLeak",
    "aliases": [],
    "category": "Module",
    "summary": "防坐标泄露：取消可能包含真实坐标的聊天包（如误发 baritone 命令/路径点）；可用 rangeCheck 与 rangeFactor 设置范围。",
    "usage": [
      "antiLeak on/off",
      "antiLeak rangeCheck on/off",
      "antiLeak rangeFactor <number>"
    ]
  },
  {
    "name": "autoArmor",
    "aliases": [],
    "category": "Module",
    "summary": "自动穿上背包里最好的盔甲。",
    "usage": [
      "autoArmor on/off"
    ]
  },
  {
    "name": "autoDisconnect",
    "aliases": [
      "autoLog"
    ],
    "category": "Module",
    "summary": "满足条件时自动断开连接（低血量、雷雨、未知玩家、图腾不足等），并可取消自动重连。",
    "usage": [
      "autoDisconnect on/off",
      "autoDisconnect health on/off",
      "autoDisconnect health <integer>",
      "autoDisconnect thunder on/off",
      "autoDisconnect unknownPlayer on/off",
      "autoDisconnect totemPop on/off",
      "autoDisconnect totemPop minTotemsRemaining <count>",
      "autoDisconnect whilePlayerConnected on/off",
      "autoDisconnect autoClientDisconnect on/off",
      "autoDisconnect cancelAutoReconnect on/off"
    ]
  },
  {
    "name": "autoDrop",
    "aliases": [],
    "category": "Module",
    "summary": "自动丢弃背包物品；按 all/whitelist/blacklist 模式配置。",
    "usage": [
      "autoDrop on/off",
      "autoDrop mode <all/whitelist/blacklist>",
      "autoDrop add/del <item>",
      "autoDrop addAll <item1>,<item2>,...",
      "autoDrop list",
      "autoDrop clear",
      "autoDrop delay <ticks>",
      "autoDrop dropStack on/off",
      "autoDrop rotation on/off",
      "autoDrop rotation sync",
      "autoDrop rotation <yaw> <pitch>"
    ]
  },
  {
    "name": "autoEat",
    "aliases": [],
    "category": "Module",
    "summary": "血量或饥饿低于阈值时自动吃食物；可设置食物模式/黑名单。",
    "usage": [
      "autoEat on/off",
      "autoEat health <int>",
      "autoEat hunger <int>",
      "autoEat warning on/off",
      "autoEat allowUnsafeFood on/off",
      "autoEat mode <all/whitelist/blacklist>",
      "autoEat add/del <food>",
      "autoEat addAll <food1>,<food2>,...",
      "autoEat list",
      "autoEat clear"
    ]
  },
  {
    "name": "autoFish",
    "aliases": [],
    "category": "Module",
    "summary": "自动抛竿和收竿钓鱼；钓鱼本身能防挂机，建议同时关闭 AntiAFK。",
    "usage": [
      "autoFish on/off",
      "autoFish rotation <yaw> <pitch>",
      "autoFish rotation sync"
    ]
  },
  {
    "name": "autoMend",
    "aliases": [],
    "category": "Module",
    "summary": "自动把损坏且带经验修补的物品放到副手，用于在经验农场修理装备。",
    "usage": [
      "autoMend on/off"
    ]
  },
  {
    "name": "autoOmen",
    "aliases": [],
    "category": "Module",
    "summary": "自动喝背包里的不祥之兆药水，适用于袭击农场。",
    "usage": [
      "autoOmen on/off",
      "autoOmen whileRaidActive on/off",
      "autoOmen whileOmenActive on/off"
    ]
  },
  {
    "name": "autoReconnect",
    "aliases": [],
    "category": "Module",
    "summary": "断线后自动重连；可设置延迟和最大次数。",
    "usage": [
      "autoReconnect on/off",
      "autoReconnect delay <seconds>",
      "autoReconnect maxAttempts <number>"
    ]
  },
  {
    "name": "autoReply",
    "aliases": [],
    "category": "Module",
    "summary": "收到悄悄话时自动回复自定义消息。",
    "usage": [
      "autoReply on/off",
      "autoReply cooldown <seconds>",
      "autoReply message <message>"
    ]
  },
  {
    "name": "autoRespawn",
    "aliases": [],
    "category": "Module",
    "summary": "死亡后自动重生。",
    "usage": [
      "autoRespawn on/off",
      "autoRespawn delay <milliseconds>"
    ]
  },
  {
    "name": "autoTotem",
    "aliases": [],
    "category": "Module",
    "summary": "血量低于阈值时，自动把不死图腾放到副手。",
    "usage": [
      "autoTotem on/off",
      "autoTotem inGame on/off",
      "autoTotem health <int>",
      "autoTotem popAlert on/off",
      "autoTotem popAlert mention on/off",
      "autoTotem noTotemsAlert on/off",
      "autoTotem noTotemsAlert mention on/off"
    ]
  },
  {
    "name": "chatHistory",
    "aliases": [],
    "category": "Module",
    "summary": "缓存最近的聊天（含悄悄话/系统消息），并在玩家或旁观者连接本地代理时发送给他们。",
    "usage": [
      "chatHistory on/off",
      "chatHistory seconds <seconds>",
      "chatHistory maxCount <maxCount>",
      "chatHistory spectators on/off"
    ]
  },
  {
    "name": "click",
    "aliases": [],
    "category": "Module",
    "summary": "模拟对前方方块/实体左键或右键点击；支持长按、间隔、使用物品、潜行、强制旋转等。",
    "usage": [
      "click left",
      "click left target <any/none/entity/block>",
      "click left hold",
      "click left hold interval <ticks>",
      "click right",
      "click right target <any/none/entity/block>",
      "click right useItem",
      "click right useItem <mainHand/offHand>",
      "click right hold",
      "click right hold <mainHand/offHand/alternate>",
      "click right hold interval <ticks>",
      "click addedBlockReach <float>",
      "click addedEntityReach <float>",
      "click hold forceRotation on/off",
      "click hold forceRotation <yaw> <pitch>",
      "click hold sneak on/off",
      "click hold target <any/none/entity/block>",
      "click stop"
    ]
  },
  {
    "name": "coordObf",
    "aliases": [],
    "category": "Module",
    "summary": "坐标混淆模块：random/constant/atLocation 等模式，防止真实坐标泄露；还可混淆基岩、生物群系、光照等。",
    "usage": [
      "coordObf on/off",
      "coordObf mode <random/constant/atLocation>",
      "coordObf regenOnTpMinDistance <blocks>",
      "coordObf randomMinDistanceFromSelf <blocks>",
      "coordObf randomMinDistanceFromSpawn <blocks>",
      "coordObf randomMaxDistanceFromSpawn <blocks>",
      "coordObf constantOffset <x> <z>",
      "coordObf constantOffsetNetherTranslate on/off",
      "coordObf constantOffsetMinSpawnDistance <blocks>",
      "coordObf atLocation <x> <z>",
      "coordObf obfuscateBedrock on/off",
      "coordObf obfuscateBiomes on/off",
      "coordObf obfuscateBiomesKey <biomeId>",
      "coordObf obfuscateLighting on/off",
      "coordObf eyeOfEnderDisconnect on/off",
      "coordObf blockOffsetsDisconnect on/off",
      "coordObf validateSetup on/off"
    ]
  },
  {
    "name": "extraChat",
    "aliases": [],
    "category": "Module",
    "summary": "额外的聊天功能与显示修改。",
    "usage": [
      "extraChat on/off",
      "extraChat hideChat on/off",
      "extraChat hideWhispers on/off",
      "extraChat hideDeathMessages on/off",
      "extraChat showConnectionMessages on/off",
      "extraChat insertClickableLinks on/off",
      "extraChat hide2b2tActionBarText on/off",
      "extraChat whisperCommand <command>",
      "extraChat replace2b2tChatCommands on/off",
      "extraChat prefix on/off",
      "extraChat prefix set <prefix>",
      "extraChat suffix on/off",
      "extraChat suffix set <suffix>",
      "extraChat suffix random on/off"
    ]
  },
  {
    "name": "ignore",
    "aliases": [],
    "category": "Module",
    "summary": "屏蔽指定玩家的聊天、死亡消息和通知。",
    "usage": [
      "ignore add/del <player>",
      "ignore addAll <player 1>,<player 2>...",
      "ignore list",
      "ignore clear"
    ]
  },
  {
    "name": "killAura",
    "aliases": [
      "ka"
    ],
    "category": "Module",
    "summary": "攻击附近实体；可配置玩家/敌对/中立/自定义目标和是否切换武器。",
    "usage": [
      "killAura on/off",
      "killAura attackDelay <ticks>",
      "killAura tpsSync on/off",
      "killAura targetPlayers on/off",
      "killAura targetHostileMobs on/off",
      "killAura targetHostileMobs onlyAggressive on/off",
      "killAura targetNeutralMobs on/off",
      "killAura targetNeutralMobs onlyAggressive on/off",
      "killAura targetCustom on/off",
      "killAura targetCustom add/del <entityType>",
      "killAura weaponSwitch on/off",
      "killAura weaponType <any/sword/axe>",
      "killAura weaponMaterial <any/diamond/netherite>",
      "killAura raycast on/off",
      "killAura priority <none/nearest>"
    ]
  },
  {
    "name": "modulePriority",
    "aliases": [],
    "category": "Module",
    "summary": "设置模块优先级；高优先级模块的旋转、点击等动作会优先执行（通常不建议乱改）。",
    "usage": [
      "modulePriority autoTotem <default/int>",
      "modulePriority autoArmor <default/int>",
      "modulePriority autoEat <default/int>",
      "modulePriority autoOmen <default/int>",
      "modulePriority click <default/int>",
      "modulePriority killAura <default/int>",
      "modulePriority pathfinder <default/int>",
      "modulePriority spawnPatrol <default/int>",
      "modulePriority antiAfk <default/int>",
      "modulePriority autoMend <default/int>",
      "modulePriority autoDrop <default/int>",
      "modulePriority autoFish <default/int>",
      "modulePriority spook <default/int>",
      "modulePriority list"
    ]
  },
  {
    "name": "multi",
    "aliases": [
      "x"
    ],
    "category": "Module",
    "summary": "连续执行多条命令，命令之间用 ,, 分隔；示例：multi friend add xxx,,say hello。",
    "usage": [
      "multi <command1>,,<command2>..."
    ]
  },
  {
    "name": "pathfinder",
    "aliases": [
      "path",
      "b"
    ],
    "category": "Module",
    "summary": "Baritone 自动寻路：goto、follow、thisway、getTo、mine、place、break、pickup、clearArea 等。",
    "usage": [
      "pathfinder goto <x> <z>",
      "pathfinder goto <x> <y> <z>",
      "pathfinder goto <waypointId>",
      "pathfinder stop",
      "pathfinder follow",
      "pathfinder follow <playerName>",
      "pathfinder thisway <blocks>",
      "pathfinder getTo <block>",
      "pathfinder mine <block>",
      "pathfinder click <left/right> <x> <y> <z>",
      "pathfinder click <left/right> <waypointId>",
      "pathfinder click <left/right> entity <type/id>",
      "pathfinder break <x> <y> <z>",
      "pathfinder place <x> <y> <z> <item>",
      "pathfinder near <x> <y> <z> <rangeSq>",
      "pathfinder pickup",
      "pathfinder pickup <item>",
      "pathfinder clearArea <pos1> <pos2>",
      "pathfinder status",
      "pathfinder settings"
    ]
  },
  {
    "name": "pearlLoader",
    "aliases": [
      "pl"
    ],
    "category": "Module",
    "summary": "加载配置好的末影珍珠位置；位置必须是可交互方块（拉杆、按钮、活板门等）且无遮挡。",
    "usage": [
      "pearlLoader add <id> <x> <y> <z>",
      "pearlLoader del <id>",
      "pearlLoader load <id>",
      "pearlLoader list",
      "pearlLoader returnToStartPos on/off"
    ]
  },
  {
    "name": "rateLimiter",
    "aliases": [],
    "category": "Module",
    "summary": "限制玩家登录频率（按 IP）和收包频率（按连接）；超过限制会断开连接。",
    "usage": [
      "rateLimiter login on/off",
      "rateLimiter login rateLimit <seconds>",
      "rateLimiter packet on/off",
      "rateLimiter packet interval <seconds>",
      "rateLimiter packet rateLimit <int>"
    ]
  },
  {
    "name": "replay",
    "aliases": [],
    "category": "Module",
    "summary": "录制 ReplayMod 回放；可选上传到 Discord 或文件站。",
    "usage": [
      "replay start",
      "replay stop",
      "replay discordUpload on/off",
      "replay fileIoUpload on/off",
      "replay maxRecordingTime <minutes>",
      "replay autoRecord mode <off/proxyConnected/playerConnected/health>",
      "replay autoRecord health <integer>",
      "replay featureFlags on/off"
    ]
  },
  {
    "name": "requeue",
    "aliases": [],
    "category": "Module",
    "summary": "持续取消 KeepAlive 包直到被踢回 2b2t 排队起点；相当于 queue skip，可用于重置玩家状态。",
    "usage": [
      "requeue"
    ]
  },
  {
    "name": "respawn",
    "aliases": [],
    "category": "Module",
    "summary": "执行一次重生。",
    "usage": [
      "respawn"
    ]
  },
  {
    "name": "rotate",
    "aliases": [],
    "category": "Module",
    "summary": "让 bot 转动到指定朝向；注意其他模块之后可能再次改变朝向。",
    "usage": [
      "rotate <yaw> <pitch>",
      "rotate yaw <yaw>",
      "rotate pitch <pitch>"
    ]
  },
  {
    "name": "sendMessage",
    "aliases": [
      "say",
      "m"
    ],
    "category": "Module",
    "summary": "在游戏内发送消息（命令别名 say）。",
    "usage": [
      "sendMessage <message>"
    ]
  },
  {
    "name": "sessionTimeLimit",
    "aliases": [],
    "category": "Module",
    "summary": "在接近 2b2t 会话时长上限时于游戏内发出提醒。",
    "usage": [
      "sessionTimeLimit on/off",
      "sessionTimeLimit refresh",
      "sessionTimeLimit ingame list",
      "sessionTimeLimit ingame add <minutes>",
      "sessionTimeLimit ingame del <minutes>",
      "sessionTimeLimit ingame clear",
      "sessionTimeLimit discord list",
      "sessionTimeLimit discord add <minutes>",
      "sessionTimeLimit discord add <minutes> mention",
      "sessionTimeLimit discord del <minutes>",
      "sessionTimeLimit discord clear"
    ]
  },
  {
    "name": "skin",
    "aliases": [],
    "category": "Module",
    "summary": "临时把客户端显示的皮肤换成另一位玩家的（仅本地显示，只影响你自己看到的外观）。",
    "usage": [
      "skin <playerName>"
    ]
  },
  {
    "name": "spammer",
    "aliases": [
      "spam"
    ],
    "category": "Module",
    "summary": "定时/重复在游戏内发消息或悄悄话；容易被禁言，谨慎使用。",
    "usage": [
      "spammer on/off",
      "spammer whisper on/off",
      "spammer whilePlayerConnected on/off",
      "spammer delayTicks <int>",
      "spammer randomOrder on/off",
      "spammer appendRandom on/off",
      "spammer list",
      "spammer clear",
      "spammer add <message>",
      "spammer addAt <index> <message>",
      "spammer addAll <message 1>,,<message 2>...",
      "spammer del <index>"
    ]
  },
  {
    "name": "spawnPatrol",
    "aliases": [],
    "category": "Module",
    "summary": "在出生点巡逻，发现玩家会追踪；若启用 KillAura 还会攻击。",
    "usage": [
      "spawnPatrol on/off",
      "spawnPatrol goal <x> <y> <z>",
      "spawnPatrol maxPatrolRange <blocks>",
      "spawnPatrol targetOnlyNakeds on/off",
      "spawnPatrol targetOnlyBedrock on/off",
      "spawnPatrol stickyTargeting on/off",
      "spawnPatrol targetAttackers on/off",
      "spawnPatrol nether on/off",
      "spawnPatrol stuckKill on/off",
      "spawnPatrol stuckKill seconds <seconds>",
      "spawnPatrol stuckKill minDist <blocks>",
      "spawnPatrol stuckKill antiStuck on/off",
      "spawnPatrol ignore add/del <player>",
      "spawnPatrol ignore addAll <player1,player2,...>",
      "spawnPatrol ignore clear",
      "spawnPatrol ignore list"
    ]
  },
  {
    "name": "spook",
    "aliases": [],
    "category": "Module",
    "summary": "盯着视野中的玩家并转动视角，让对局中的其他人误以为你在操作（伪装真人）。",
    "usage": [
      "spook on/off",
      "spook mode <visualRange/nearest>"
    ]
  },
  {
    "name": "stalk",
    "aliases": [],
    "category": "Module",
    "summary": "有玩家加入或离开时发送提醒。",
    "usage": [
      "stalk on/off",
      "stalk list",
      "stalk add/del <player>"
    ]
  },
  {
    "name": "swap",
    "aliases": [],
    "category": "Module",
    "summary": "把当前控制玩家切换到旁观模式。",
    "usage": [
      "swap",
      "swap force"
    ]
  },
  {
    "name": "switch",
    "aliases": [],
    "category": "Module",
    "summary": "将已连接的玩家切换到另一个 MC 服务器；目标服务器需支持 transfer 且版本兼容。",
    "usage": [
      "switch",
      "switch register <name> <address> <port>",
      "switch del <name>",
      "switch clear",
      "switch list",
      "switch <name>"
    ]
  },
  {
    "name": "tasks",
    "aliases": [
      "task"
    ],
    "category": "Module",
    "summary": "[BETA] 按延迟、间隔或事件（连接/死亡/断开/上线/玩家连接等）自动执行命令。",
    "usage": [
      "tasks add timed <id> <delay> <command>",
      "tasks add interval <id> <startDelay> <repeatDelay> <command>",
      "tasks add event <id> <connect/death/disconnect/online/playerConnect/playerDisconnect> <repeat/once> <command>",
      "tasks del <id>",
      "tasks list",
      "tasks clear",
      "tasks logCommandActionOutput on/off",
      "tasks taskCommandExecutedNotification on/off"
    ]
  },
  {
    "name": "tickRate",
    "aliases": [],
    "category": "Module",
    "summary": "修改客户端 tick 速率（默认 20 tps；1.0=20，0.5=10，2.0=40）。",
    "usage": [
      "tickRate <rate>"
    ]
  },
  {
    "name": "via",
    "aliases": [],
    "category": "Module",
    "summary": "配置内置 ViaVersion：管理 ZenithProxy 连接服务器以及玩家连接代理时的版本兼容映射。",
    "usage": [
      "via zenithToServer on/off",
      "via zenithToServer disableOn2b2t on/off",
      "via zenithToServer version auto",
      "via zenithToServer version <MC version>",
      "via playerToZenith on/off"
    ]
  },
  {
    "name": "visualRange",
    "aliases": [
      "vr"
    ],
    "category": "Module",
    "summary": "配置玩家进入/离开视野、登录/注销、悄悄话等提醒；可忽略好友、触发回放录制。",
    "usage": [
      "visualRange on/off",
      "visualRange list",
      "visualRange enter on/off",
      "visualRange enter mention on/off",
      "visualRange enter whisper on/off",
      "visualRange enter whisper message <message>",
      "visualRange enter whisper cooldown <seconds>",
      "visualRange enter whisper command <command>",
      "visualRange enter whisper whilePlayerConnected on/off",
      "visualRange leave on/off",
      "visualRange logout on/off",
      "visualRange ignoreFriends on/off",
      "visualRange replayRecording on/off",
      "visualRange replayRecording mode <enemy/all>",
      "visualRange replayRecording cooldown <minutes>"
    ]
  }
]

