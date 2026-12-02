# 迁移记录

> 记录"这个仓库是怎么来的、在哪、还差什么"。换机器或重装系统时按这份复现。

## 1. 基本信息

| 项 | 值 |
|---|---|
| 迁移日期 | 2026-12-02 |
| 执行环境 | 本机 Windows（`D:` 可用，OneDrive 已登录） |
| 源仓库 | `https://github.com/Darkempire78/OpenCalc` |
| 基线提交 | `0584d61`（`main`） |
| 版本信息 | versionName 3.2.1 / versionCode 54 |
| 许可证 | GPL-3.0 |
| 目标路径 | `D:\OneDrive\DouBao\offline-voice-calc` |
| 克隆方式 | `git clone --depth 1`（浅克隆，后续需要历史可 `git fetch --unshallow`） |

## 2. 已完成的动作

1. 确认 `D:\OneDrive\DouBao` 存在、目标子目录不存在。
2. `git clone --depth 1` 克隆上游到目标子目录，校验 `HEAD=0584d61`、分支 `main`。
3. 核对工程参数：`namespace/applicationId=com.darkempire78.opencalculator`、`compileSdk 35`、`minSdk 21`、`targetSdk 35`、viewBinding 开启、debug 包 `applicationIdSuffix=".debug"`。
4. 建立目录骨架：`docs/`、`tools/voice/`、`tools/adb/`、`dist/`（空目录用 `.gitkeep` 占位）。
5. 写入文档：`AGENTS.md`、`docs/PLAN.md`、`docs/VOICE-PACK.md`、`docs/ACCEPTANCE.md`、本文件。
6. 补充 `.gitignore`：`app/build/`、`/cap/`、`*.tar`，避免 junction 构建产物与验收抓包混进版本库。

未改任何上游源码、未建功能分支、未构建。

## 3. 本机环境现状

| 组件 | 状态 | 说明 |
|---|---|---|
| git | 已装，2.56.0.windows.4 | 系统 PATH 可用 |
| JDK | **未装** | `Get-Command java` 报 CommandNotFound |
| Android SDK | 未装 | 无 `adb`、无 `sdkmanager` |
| ffmpeg | 未装 | 语音包渲染与分析都需要 |
| Python | 未确认 | `tools/adb` 脚本依赖 |
| 手机 | 未连接 | USB 调试待开 |

## 4. 目标工具链布局（全部在 D 盘）

```
D:\Dev\
├── tools\
│   ├── jdk-17.x.x\
│   ├── android-sdk\
│   │   ├── cmdline-tools\latest\
│   │   ├── platform-tools\        # adb
│   │   ├── platforms\android-35\
│   │   └── build-tools\35.0.0\
│   ├── ffmpeg\bin\
│   └── python\
├── gradle-home\                   # GRADLE_USER_HOME
└── build\
    ├── .gradle\                   # 联接到仓库 .gradle
    ├── root\                      # 联接到仓库 build
    └── app\                       # 联接到仓库 app\build
```

安装命令见 `docs/PLAN.md` 第 8 节，装完必须逐条 `Get-Command` 复核真实路径，确认没有落回 `C:\Program Files` 或 `%LOCALAPPDATA%`。

## 5. 为什么用目录联接

OneDrive 会实时同步项目目录。Gradle 构建一次会产生数千个小文件，同步线程会持续占用 CPU 和磁盘，表现为"编译卡死"。把 `build`、`.gradle`、`app\build` 联接到 `D:\Dev\build`，源码仍在 OneDrive，产物不进同步范围。

```powershell
cmd /c mklink /J ".gradle" "D:\Dev\build\.gradle"
cmd /c mklink /J "build"    "D:\Dev\build\root"
cmd /c mklink /J "app\build" "D:\Dev\build\app"
```

注意：junction 已存在时 `mklink` 会失败，重装系统后先确认目标为空或先删除旧联接（只删联接，不删目标内容）。

## 6. 迁移后待办

- [ ] 安装 JDK 17 / Android SDK / ffmpeg / Python 到 `D:\Dev\tools`
- [ ] 设置 `JAVA_HOME`、`ANDROID_HOME`、`GRADLE_USER_HOME`、`Path`（用户级）
- [ ] 建立三处目录联接
- [ ] 首次 `.\gradlew.bat :app:assembleDebug` 通过，产物落 `dist\`
- [ ] 创建分支 `feat/offline-voice`
- [ ] 手机开 USB 调试并完成 `adb devices` 授权
- [ ] 首次提交：迁移与文档（`chore: migrate repo + docs`）

## 7. 复现命令（新机器）

```powershell
Set-Location 'D:\OneDrive\DouBao'
git clone --depth 1 https://github.com/Darkempire78/OpenCalc.git offline-voice-calc
Set-Location .\offline-voice-calc
New-Item -ItemType Directory -Force docs, tools\voice, tools\adb, dist | Out-Null
# 然后按 docs\PLAN.md 第 8 节装工具链
```
