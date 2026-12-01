# 汽水音乐自动领时长 · 安卓版

AScript 工程，跑在安卓手机上。原 iOS 版在 `D:\agentCode\qishuiAScriptProject`（未改动）。

## 一、手机装 AScript

手机浏览器打开 `https://as.airscript.cn/getApk?sys=2`（64 位），下载安装。
老机型/模拟器用 32 位：`http://as.airscript.cn/getApk`

装完打开 App，按提示开**无障碍权限**（这是点击的关键，不开启点了没用）。

## 二、把工程弄到手机上

1. 手机和电脑连**同一个 WiFi**
2. 手机打开 AScript → 点「**开发者**」→ 页面上有一行「局域网 IP：192.168.x.x」
3. 电脑浏览器输入这个 IP，打开的是 **Web-IDE**
4. 点「开始研发」→「**创建工程**」，名字填 `qishuiAndroid`
5. 打开工程里的 `__init__.py`，把本目录 `__init__.py` 的内容全选粘贴进去
6. 在 Web-IDE 左侧文件树里进 `res/img`，把本目录 `res/img` 下的 4 张 png 上传进去
   （传不了也能跑，只是桌面包名兜底和直播间关按钮会退化成 OCR）

## 三、跑

Web-IDE 里点 ▶️ 运行。日志会滚动打印每一轮。

第一次跑建议：脚本启动汽水音乐后，**手动点一次右上角「免」字**进入第一个广告，之后全自动。

## 出问题看这里

| 现象 | 原因 | 怎么办 |
|---|---|---|
| 起不来 App | 包名不对 | 改 `APP_PACKAGE`（第 21 行）；`adb shell pm list packages \| findstr music` 查 |
| 有识别日志但点不动 | 运行模式是图色/HID | 切**无障碍模式** |
| 找不到「领取成功」 | 界面改版/坐标偏 | 改顶部 `REGIONS` 对应那一行百分比 |
| 一直"本轮没广告" | 还没进广告 / 额度用完 | 手动点「免」字进广告；或等次日 |

## 常用调整

- `MAX_IDLE_ROUNDS = 10`：连续多少轮领不到就自动退出
- `AD_TIMEOUT = 30`：单轮等广告结束的最长秒数
- `OCR_ENGINE = "paddle"`：可换 `"mlkit"`（更快）

## 文件

```
qishuiAndroid/
├── __init__.py      # 全部逻辑，配置区在顶部
├── res/img/         # 4 张模板图
└── .vscode/         # 已设为 Android 平台
```
