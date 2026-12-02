# v1.0 发布记录

## 版本

| 项 | 值 |
|---|---|
| versionName | `1.0` |
| versionCode | `55` |
| applicationId | `com.darkempire78.opencalculator` |
| debug applicationId | `com.darkempire78.opencalculator.debug` |
| 签名 | 独立 release keystore（非 debug key） |
| 证书 SHA-256 | `9939f83db113ee1f47a9a3627b9f730eb971145b9798502f019dc131409f9732` |
| APK | `dist\OpenCalc-Voice-1.0-release.apk` / 3,642,353 bytes |
| SHA-256 | `6792574D15AABEE62248586D01B9700A9DAD3333E9232E47EA4343ED5E39494F` |

本版包含“静音时播报”开关，默认关闭：铃声静音/振动下不朗读按键与结果，开启后照常朗读；TalkBack 路径不受影响。

## 签名材料

- keystore：`dist\keystore\opencalc-voice-release.jks`
- 配置：仓库根目录 `keystore.properties`
- 两者都被 `.gitignore` 排除，**不要提交、不要外传**。后续升级必须继续使用同一把 key，否则无法覆盖安装。

## 构建与核对

```powershell
.\gradlew.bat -I D:\gradle-build\builddir.init.gradle `
  --project-cache-dir D:\gradle-build\offline-voice-calc\project-cache `
  :app:testDebugUnitTest :app:assembleRelease --no-daemon

aapt dump badging D:\gradle-build\offline-voice-calc\app\outputs\apk\release\app-release.apk
apksigner verify --print-certs D:\gradle-build\offline-voice-calc\app\outputs\apk\release\app-release.apk
```

核对项：`versionName=1.0`、`versionCode=55`、无 `INTERNET`、96 个 `.pcm`、证书为上面的 release 证书。

## 发布

- GitHub tag：`v1.0`（指向包含静音开关的合并提交）
- Release：`https://github.com/LeonSone/offline-voice-calc/releases/tag/v1.0`
- 附件：`OpenCalc-Voice-1.0-release.apk`（2026-12-02 已替换为 3,642,353 bytes 的最终包，旧 3,641,556 bytes 不再提供）
