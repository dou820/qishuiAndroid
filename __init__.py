# -*- coding: utf-8 -*-
"""
汽水音乐 · 安卓版（AScript / Android）
--------------------------------------
流程：启动 App -> 跳过开屏广告 -> 等广告结束 -> 点「领取成功」-> 点「领取奖励」-> 自动下一轮

原 iOS 版工程在 D:\\agentCode\\qishuiAScriptProject，未做任何改动。

AScript 工程入口约定：
  - 文件必须叫 __init__.py
  - 主体直接写在顶层，不要写 if __name__ == "__main__"
"""

import time
import traceback

from ascript.android import action, system
from ascript.android.system import Device
from ascript.android.screen import Ocr, FindImages


# ==================== 配置区（只改这里） ====================
APP_PACKAGE = "com.luna.music"   # 汽水音乐安卓包名（adb shell pm list packages | findstr music 核准）
APP_NAME = "汽水音乐"             # 包名启动失败时按应用名兜底
OCR_ENGINE = "paddle"            # paddle(PP-OCR V5) / mlkit
MAX_IDLE_ROUNDS = 10             # 连续 N 轮没领到 -> 认为当日额度用完，自动退出
AD_TIMEOUT = 30                  # 单轮等广告倒计时结束的最长秒数
CLICK_GAP = 0.8                  # 每次点击后等待秒数


# ==================== 坐标区（屏幕百分比，换机型不用改） ====================
# 每项 = (左, 上, 右, 下)，取值 0~1，运行时乘屏幕宽高
REGIONS = {
    "skip":      (0.800, 0.060, 0.970, 0.100),   # 开屏「跳过」
    "claim_top": (0.550, 0.030, 1.000, 0.140),   # 右上角「领取成功」
    "reward":    (0.130, 0.250, 0.870, 0.700),   # 弹窗「领取奖励」
    "more_live": (0.694, 0.099, 0.971, 0.145),   # 直播间右上「更多直播」
    "follow":    (0.000, 0.050, 0.560, 0.107),   # 直播间左上「关注」
    "close_btn": (0.619, 0.055, 1.000, 0.100),   # 直播间关闭按钮(×)
    "pay":       (0.044, 0.877, 0.953, 0.963),   # 底部「元开通」(续费会员弹窗)
}

W = 1080
H = 1920


# ==================== 基础工具 ====================

def log(msg):
    print("[%s] %s" % (time.strftime("%H:%M:%S"), msg))


def region(name):
    """把百分比坐标换算成当前屏幕的像素矩形 [x, y, x1, y1]"""
    x1, y1, x2, y2 = REGIONS[name]
    return [int(W * x1), int(H * y1), int(W * x2), int(H * y2)]


def tap(x, y, label=""):
    """点击 + 固定间隔，异常不外抛"""
    try:
        action.click(int(x), int(y))
        if label:
            log("  点击 [%s] (%d,%d)" % (label, int(x), int(y)))
        time.sleep(CLICK_GAP)
        return True
    except Exception as e:
        log("  点击失败 [%s]: %s" % (label, e))
        return False


def find(pattern, name, label=""):
    """在 name 区域找文字，命中返回 dict，否则 None"""
    try:
        r = Ocr.find(pattern, rect=region(name))
        if r and r.get("center_x", 0) > 0 and r.get("center_y", 0) > 0:
            if label:
                log("  命中 [%s] '%s' 置信度=%s (%d,%d)"
                    % (label, r.get("text", ""), r.get("confidence", 0),
                       r["center_x"], r["center_y"]))
            return r
    except Exception as e:
        log("  识别异常 [%s]: %s" % (label or pattern, e))
    return None


def wait_find(pattern, name, timeout, label=""):
    """在 timeout 秒内反复找，命中就返回结果"""
    end = time.time() + timeout
    while time.time() < end:
        r = find(pattern, name, label)
        if r:
            return r
        time.sleep(0.35)
    return None


# ==================== 步骤 1：启动 App ====================

def open_app():
    log("步骤 1/4 启动汽水音乐")
    for target, desc in ((APP_PACKAGE, "包名"), (APP_NAME, "应用名")):
        if not target:
            continue
        try:
            system.open(target)
            log("  已按%s启动: %s" % (desc, target))
        except Exception as e:
            log("  按%s启动失败: %s" % (desc, e))
            continue

        # 用前台包名确认（最多 1.5s）；取不到前台信息就当成功，不卡流程
        fg = None
        for _ in range(5):
            try:
                fg = system.get_foreground_app()
            except Exception:
                fg = None
                break
            if fg == APP_PACKAGE:
                break
            time.sleep(0.3)
        if fg is None or fg == APP_PACKAGE:
            return True
        log("  前台是 %s，不是 %s，换下一种方式" % (fg, APP_PACKAGE))

    log("  改用桌面图标兜底")
    try:
        pos = FindImages.find("qishuiyinyue.png", confidence=0.75, scale_range=[0.5, 2.0])
    except Exception as e:
        # 没上传 res/img 时会走到这里，不能因此让整个脚本崩掉
        log("  找图失败（可能没上传 res/img）: %s" % e)
        pos = None
    if pos:
        tap(pos["center_x"], pos["center_y"], "桌面图标")
        time.sleep(2.5)
        return True
    log("  找不到汽水音乐图标，请手动打开 App")
    return False


# ==================== 步骤 2：跳过开屏广告 ====================

def skip_splash(timeout=5):
    log("步骤 2/4 跳过开屏广告（最多 %ds）" % timeout)
    end = time.time() + timeout
    while time.time() < end:
        r = find(r"跳过", "skip", "开屏跳过")
        if r:
            tap(r["center_x"], r["center_y"], "跳过")
            return True
        time.sleep(0.2)
    log("  没检测到开屏广告，继续")
    return False


# ==================== 步骤 3：等广告结束 ====================

def close_live_room():
    """在直播间里：先用模板图找关闭按钮，失败再 OCR 找 ×"""
    pos = None
    try:
        pos = FindImages.find("img_zhibojian-close01.png", rect=region("close_btn"),
                              confidence=0.7, scale_range=[0.5, 2.0])
        if pos:
            log("  模板图匹配到关闭按钮 置信度=%.2f (%d,%d)"
                % (pos.get("confidence", 0), pos["center_x"], pos["center_y"]))
    except Exception as e:
        log("  模板找图异常: %s" % e)

    if not pos:
        pos = find(r"[×✕✖X✗]", "close_btn", "关闭按钮(OCR)")

    if pos:
        tap(pos["center_x"], pos["center_y"], "关闭直播间")
        time.sleep(1.2)
        return True
    log("  直播间里没找到关闭按钮")
    return False


def dismiss_pay_popup():
    """「续费会员」弹窗：底部出现『元开通』时，点弹窗上方遮罩关掉它"""
    r = find(r"元开通", "pay", "续费弹窗")
    if not r:
        return False
    tap(int(W * 0.5), int(H * 0.30), "弹窗遮罩")
    time.sleep(1.2)
    return True


def wait_ad(timeout=AD_TIMEOUT):
    """等广告倒计时结束（右上角「领取成功」出现即算结束）"""
    log("步骤 3/4 等广告结束（最长 %ds）" % timeout)
    end = time.time() + timeout
    while time.time() < end:
        if Ocr.exists(r"领取成功", rect=region("claim_top")):
            return True

        # 直播间广告没有倒计时，需要主动关掉
        try:
            in_live = (Ocr.exists(r"更多直播", rect=region("more_live"))
                       or Ocr.exists(r"关注", rect=region("follow")))
        except Exception:
            in_live = False
        if in_live:
            log("  检测到直播间广告 -> 关闭它")
            close_live_room()
            continue

        time.sleep(0.5)

    log("  超时：没等到「领取成功」")
    return False


# ==================== 步骤 4：领取奖励（固定两步） ====================

def claim_reward():
    log("步骤 4/4 领取奖励")

    log("  [1/2] 等并点右上角「领取成功」")
    r = wait_find(r"领取成功", "claim_top", 20, "领取成功")
    if not r:
        log("  失败：20s 内没等到「领取成功」")
        return 0
    tap(r["center_x"], r["center_y"], "领取成功")

    log("  [2/2] 等并点弹窗「领取奖励」")
    time.sleep(0.6)
    r = wait_find(r"领取奖励", "reward", 15, "领取奖励")
    if not r:
        log("  失败：15s 内没等到「领取奖励」")
        return 0
    tap(r["center_x"], r["center_y"], "领取奖励")
    time.sleep(1.5)
    return 1


# ==================== 主流程 ====================

def main():
    global W, H

    log("=" * 46)
    log("汽水音乐自动领时长 · 安卓版启动")
    log("=" * 46)

    try:
        W = int(Device.display().widthPixels)
        H = int(Device.display().heightPixels)
        log("屏幕尺寸: %d x %d" % (W, H))
    except Exception as e:
        log("取屏幕尺寸失败(%s)，按 %dx%d 计算" % (e, W, H))

    try:
        Ocr.set_engine(OCR_ENGINE)
    except Exception as e:
        log("设置 OCR 引擎失败(%s)，用默认引擎" % e)

    if not open_app():
        log("无法启动 App，脚本退出")
        return

    skip_splash(5)

    log("-" * 46)
    log("进入主循环：连续 %d 轮领不到就自动退出" % MAX_IDLE_ROUNDS)
    log("提示：进广告可以先手动点一次右上角「免」字，脚本会接管后面所有轮次")
    log("-" * 46)

    ok_count = 0
    idle = 0
    round_no = 0
    while True:
        round_no += 1
        log("---- 第 %d 轮 ----" % round_no)

        try:
            dismiss_pay_popup()
            if not wait_ad(AD_TIMEOUT):
                idle += 1
                log("  本轮没广告（连续 %d/%d）" % (idle, MAX_IDLE_ROUNDS))
                if idle >= MAX_IDLE_ROUNDS:
                    log("连续 %d 轮领不到，判定当日额度用完，退出" % MAX_IDLE_ROUNDS)
                    break
                time.sleep(2)
                continue

            if claim_reward() == 1:
                ok_count += 1
                idle = 0
                log("  ✅ 第 %d 轮领取成功，累计 %d 次" % (round_no, ok_count))
            else:
                idle += 1
                log("  本轮领取失败（连续 %d/%d）" % (idle, MAX_IDLE_ROUNDS))
                if idle >= MAX_IDLE_ROUNDS:
                    log("连续 %d 轮领取失败，退出" % MAX_IDLE_ROUNDS)
                    break
        except Exception as e:
            log("  本轮异常: %s" % e)
            idle += 1
            if idle >= MAX_IDLE_ROUNDS:
                break
            time.sleep(2)

        time.sleep(1)

    log("=" * 46)
    log("结束：共成功领取 %d 次" % ok_count)


# ==================== 入口 ====================
try:
    main()
except Exception as _e:
    log("主流程异常: %s" % _e)
    traceback.print_exc()
