# 迁移记录

> 迁移快照（2026-12-02）。环境与进度以 `docs/PLAN.md` §0 为准；本文件只记录"怎么来的"和复现步骤。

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
| 当前分支 | `feat/offline-voice` |
| 首次提交 | `0fed793`（迁移 + 文档） |

## 2. 已完成的动作

1. 确认 `D:\OneDrive\DouBao` 存在、目标子目录不存在。
2. `git clone --depth 1` 克隆上游到目标子目录，校验 `HEAD=0584d61`、分支 `main`。
3. 核对工程参数：`namespace/applicationId=com.darkempire78.opencalculator`、`compileSdk 35`、`minSdk 21`、`targetSdk 35`、viewBinding 开启、debug 包 `applicationIdSuffix=".debug"`。
4. 建立目录骨架：`docs/`、`tools/voice/`、`tools/adb/`、`dist/`（空目录用 `.gitkeep` 占位）。
5. 写入文档：`AGENTS.md`、`docs/PLAN.md`、`docs/VOICE-PACK.md`、`docs/ACCEPTANCE.md`、本文件。
6. 补充 `.gitignore`：`app/build/`、`/cap/`、`*.tar`，避免构建产物与验收抓包混进版本库。

未改任何上游源码。已建立分支 `feat/offline-voice`，首次提交 `0fed793`（`chore: migrate OpenCalc baseline and add project docs`），并完成首次 `assembleDebug`（产物 `dist\offline-voice-calc-debug.apk`，7.04MB）。

## 3. 本机环境现状

| 组件 | 状态 | 说明 |
|---|---|---|
| git | 已装，2.56.0.windows.4 | 系统 PATH 可用 |
| JDK | 已装 `D:\jdk17` | Microsoft OpenJDK 17.0.21.1 |
| Android SDK | 已装 `D:\android-sdk` | platform-tools 37.0.3 / platforms;android-35 / build-tools;35.0.0 |
| ffmpeg | 已装 `D:\ffmpeg` | 9.0.2 full build |
| Python | 已装 `D:\Python313` | 3.13.17 |
| 手机 | 未连接 | USB 调试待开 |

## 4. 工具链布局（2026-12-02 实际）

```
D:\
├── jdk17\                         # Microsoft OpenJDK 17.0.21.1
├── android-sdk\
│   ├── cmdline-tools\latest\
│   ├── platform-tools\            # adb
│   ├── platforms\android-35\
│   └── build-tools\35.0.0\
├── ffmpeg\bin\
├── Python313\                     # 3.13.17
└── gradle-home\                   # GRADLE_USER_HOME（wrapper + 依赖 + init.d\mirrors.gradle）

项目内：
offline-voice-calc\
├── .gradle\                       # 构建状态，留在项目内
├── build\
└── app\build\                     # 构建产物，留在项目内
```

安装命令见本文件 §7.1，装完必须逐条 `Get-Command` 复核真实路径，确认没有落回 `C:\Program Files` 或 `%LOCALAPPDATA%`。

## 5. 构建目录为什么留在项目内

原方案是把 `build`、`.gradle`、`app\build` 联接到 `D:\Dev\build`，避免 OneDrive 同步数千个构建小文件。2026-12-02 用户明确要求构建内容放在项目文件夹中，因此取消 junction，构建目录直接生成在项目内。

如果 OneDrive 同步明显拖慢构建，在 OneDrive 客户端把 `build`、`app\build`、`.gradle` 设为不同步即可，不改目录结构。

## 6. 迁移后待办

- [x] 安装 JDK 17 / Android SDK / ffmpeg / Python 到 D 盘工具名目录（`D:\jdk17`、`D:\android-sdk`、`D:\ffmpeg`、`D:\Python313`）
- [x] 设置 `JAVA_HOME`、`ANDROID_HOME`、`ANDROID_SDK_ROOT`、`GRADLE_USER_HOME`、`Path`（用户级）
- [x] ~~建立三处目录联接~~（2026-12-02 取消，构建目录留项目内）
- [x] 首次 `.\gradlew.bat :app:assembleDebug` 通过（3m38s），产物落 `dist\offline-voice-calc-debug.apk`
- [x] 创建分支 `feat/offline-voice`（2026-12-02）
- [ ] 手机开 USB 调试并完成 `adb devices` 授权
- [x] 首次提交：迁移与文档（`chore: migrate OpenCalc baseline and add project docs`，`0fed793`）

## 7. 复现命令（新机器）

```powershell
Set-Location 'D:\OneDrive\DouBao'
git clone --depth 1 https://github.com/Darkempire78/OpenCalc.git offline-voice-calc
Set-Location .\offline-voice-calc
New-Item -ItemType Directory -Force docs, tools\voice, tools\adb, dist | Out-Null
git checkout -b feat/offline-voice
git add -A
git commit -m "chore: migrate OpenCalc baseline and add project docs"
# 然后按 §7.1 装工具链
```

### 7.1 工具链安装命令（2026-12-02 实测）

```powershell
# JDK 17（Microsoft 源；Adoptium 曾卡死）
Invoke-WebRequest "https://aka.ms/download-jdk/microsoft-jdk-17-windows-x64.zip" -OutFile "$env:TEMP\jdk17-ms.zip"
Expand-Archive "$env:TEMP\jdk17-ms.zip" "D:\gradle-home\tmp\jdk"
Move-Item "D:\gradle-home\tmp\jdk\jdk-17.0.21.1+2" "D:\jdk17"

# Android SDK
Invoke-WebRequest "https://dl.google.com/android/repository/commandlinetools-win-11076708_latest.zip" -OutFile "$env:TEMP\cmdline-tools.zip"
Expand-Archive "$env:TEMP\cmdline-tools.zip" "D:\android-sdk\cmdline-tools"
Rename-Item "D:\android-sdk\cmdline-tools\cmdline-tools" "D:\android-sdk\cmdline-tools\latest"
sdkmanager.bat --sdk_root=D:\android-sdk --licenses < y.txt   # 许可走 stdin，管道不生效
sdkmanager.bat --sdk_root=D:\android-sdk "platform-tools" "platforms;android-35" "build-tools;35.0.0"

# 环境变量（用户级）：JAVA_HOME=D:\jdk17；ANDROID_HOME/ANDROID_SDK_ROOT=D:\android-sdk；GRADLE_USER_HOME=D:\gradle-home
# Path 前置：D:\jdk17\bin、D:\android-sdk\platform-tools、D:\android-sdk\cmdline-tools\latest\bin、D:\ffmpeg\bin、D:\Python313、D:\Python313\Scripts

.\gradlew.bat :app:assembleDebug
```

ffmpeg 9.0.2 full build 解压到 `D:\ffmpeg`，Python 3.13.17 装到 `D:\Python313`。镜像：`gradle-wrapper.properties` 走腾讯镜像；`D:\gradle-home\init.d\mirrors.gradle` 用阿里云 public + Google Maven 直连。
