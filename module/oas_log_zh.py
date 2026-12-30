# -*- coding: utf-8 -*-
"""OAS 引擎日志中文过滤器（只改显示文字，不改任何功能逻辑）。

用法：在 module/logger.py 里实例化 logger 后调用 install(logger)。
"""
import logging
import re

_NUM = None

_RULES = [
    # --- UI / 页面导航 ---
    (re.compile(r'^<<<\s*UI GOTO\s+(.+?)\s*>>>$'), r'<<< 界面跳转 \1 >>>'),
    (re.compile(r'^<<< APP START >>>$'), '<<< 启动游戏 >>>'),
    (re.compile(r'^<<< APP LOGIN >>>$'), '<<< 登录游戏 >>>'),
    (re.compile(r'^<<< APP RESTART >>>$'), '<<< 重启游戏 >>>'),
    (re.compile(r'^<<< START ACTIVATION >>>$'), '<<< 开始结界寄养 >>>'),
    (re.compile(r'^Page switch: (.+) -> (.+)$'), r'页面切换：\1 -> \2'),
    (re.compile(r'^Page arrived (\S+)$'), r'到达页面 \1'),
    (re.compile(r'^(\[[\d.]+s\]) Page arrived (\S+)$'), r'\1 到达页面 \2'),
    (re.compile(r'^\[UI\] (\S+)$'), r'[界面] \1'),
    (re.compile(r'^Current page: (\S+)\. Following path:$'), r'当前页面：\1。路径：'),
    (re.compile(r'^\[([\d.]+)s\] Click \((.*)\) @ (.+)$'), r'[\1s] 点击 (\2) @ \3'),
    (re.compile(r'^\[([\d.]+)s\] Swipe \((.*)\) -> \((.*)\), ([\d.]+)$'), r'[\1s] 滑动 (\2) -> (\3), \4'),
    (re.compile(r'^Click \((\d+),\s*(\d+)\) @ (.+)$'), r'点击 (\1, \2) @ \3'),
    # --- 任务 ---
    (re.compile(r'^\[Task\] (.+) \((.+)\)$'), r'[任务] \1 (\2)'),
    (re.compile(r'^Task call: (.+)$'), r'调用任务：\1'),
    (re.compile(r'^([A-Za-z0-9_]+) task ended$'), r'\1 任务结束'),
    (re.compile(r'^\[([A-Za-z0-9_]+)\.scheduler\.next_run\] (.+)$'), r'[\1 下次运行] \2'),
    (re.compile(r'^\[Task\] (\S+)$'), r'[任务] \1'),
    # --- 登录 / 恢复 ---
    (re.compile(r'^Add stuck record: (.+)$'), r'记录卡死：\1'),
    (re.compile(r'^The main had already appeared, but shikigami records had not yet appeared$'),
     '庭院已出现，但式神录按钮还没出现'),
    (re.compile(r'^Login success: shikigami records button appears$'), '登录成功：式神录按钮出现'),
    (re.compile(r'^Login to main confirm \(shikigami records button appears\)$'), '确认进入庭院（式神录按钮出现）'),
    (re.compile(r'^Close yellow close$'), '关闭黄色关闭按钮'),
    (re.compile(r'^Wait until appear (.+) timeout$'), r'等待出现 \1 超时'),
    (re.compile(r'^login specific user$'), '登录指定用户'),
    (re.compile(r'^Recovery branch: game process not alive and not in foreground -> full restart$'),
     '恢复分支：游戏进程不在且不在前台 → 完全重启'),
    (re.compile(r'^Recovery branch: game process alive but in background -> bring to foreground$'),
     '恢复分支：游戏进程存活但在后台 → 切到前台'),
    # --- 皮肤/主题 ---
    (re.compile(r'^Switch main costume to (\S+)$'), r'切换主界面皮肤到 \1'),
    (re.compile(r'^Switch battle theme (\S+)$'), r'切换战斗主题 \1'),
    (re.compile(r'^Switch shikigami theme (\S+)$'), r'切换式神主题 \1'),
    # --- 战斗 ---
    (re.compile(r'^GENERAL BATTLE START$'), '开始战斗'),
    (re.compile(r'^Current count: (\d+)$'), r'当前场次：\1'),
    (re.compile(r'^Battle result: Win$'), '战斗结果：胜利'),
    (re.compile(r'^Battle result: Lose$'), '战斗结果：失败'),
    (re.compile(r'^Battle result: Draw$'), '战斗结果：平局'),
    (re.compile(r'^Arm battle stuck guard$'), '启用战斗卡死保护'),
    (re.compile(r'^Preset is enable$'), '启用预设'),
    (re.compile(r'^Switch preset timeout, use current team$'), '切换预设超时，使用当前队伍'),
    (re.compile(r'^Click preset button$'), '点击预设按钮'),
    (re.compile(r'^Select preset group$'), '选择预设分组'),
    (re.compile(r'^Click preset in switch soul$'), '在换御魂中点击预设'),
    (re.compile(r'^Click team (\d+) failed in group (\d+)$'), r'分组 \2 切换队伍 \1 失败'),
    (re.compile(r'^Switch soul_one group (\d+) team (\d+)$'), r'切换御魂 分组 \1 队伍 \2'),
    (re.compile(r'^Click RES_LOCK$'), '点击 RES_LOCK'),
    (re.compile(r'^Find one medal \[(.+?)\], order is (\d+)$'), r'找到奖章 [\1]，顺序 \2'),
    (re.compile(r'^Start attach area \[(\d+)\]$'), r'开始进攻区域 [\1]'),
    (re.compile(r'^We have no chance to attack\. Try again after 1 hour\.$'), '没有挑战次数，1 小时后再试。'),
    (re.compile(r'^We have attacked the limit count\.$'), '已达到挑战次数上限。'),
    (re.compile(r'^We have attacked the limit time\.$'), '已达到挑战时长上限。'),
    (re.compile(r'^All areas are not available, it will flush the area cache$'), '所有区域都不可用，刷新区域缓存'),
    (re.compile(r'^Area \[(\d+)\] is futile attack, skip\.$'), r'区域[\1]无法攻击，跳过。'),
    (re.compile(r'^RyouToppa has tried to attack$'), '寮突破已打完'),
    (re.compile(r'^RyouToppa is 100%$'), '寮突破已 100%'),
    (re.compile(r'^The ryou toppa is not open and you are a ryou member\.$'), '寮突破未开启且不是管理员。'),
    (re.compile(r'^As the manager of the ryou, try to start ryou toppa\.$'), '作为寮管理员，尝试开启寮突破。'),
    (re.compile(r'^Lock team\.$'), '锁定队伍。'),
    (re.compile(r'^Unlock team\.$'), '解锁队伍。'),
    (re.compile(r'^Click failure, check your click position$'), '点击失败，检查点击位置'),
    (re.compile(r'^Invitation appearing$'), '出现好友邀请'),
    (re.compile(r'^Accept friend invitation$'), '接受好友邀请'),
    (re.compile(r'^Deal with invitation done$'), '处理邀请完成'),
    (re.compile(r'^Try switch to a supported page$'), '尝试切换到支持的页面'),
    # --- 杂项 ---
    (re.compile(r'^Today is done, skip$'), '今天已完成，跳过'),
    (re.compile(r'^Store all done, skip$'), '商店全部完成，跳过'),
    (re.compile(r'^Before (.+), wait to (.+)$'), r'在 \1 之前，等到 \2'),
    (re.compile(r'^Time is not right$'), '时间未到'),
    (re.compile(r"^It's not time to challenge boss$"), '还没到挑战首领的时间'),
    (re.compile(r'^No utilize harvest$'), '没有可收取的结界经验'),
    (re.compile(r'^Utilize remaining time: (.+)$'), r'剩余收取时间：\1'),
    (re.compile(r'^Reward box$'), '奖励箱'),
    (re.compile(r'^Card is using$'), '结界卡使用中'),
    (re.compile(r'^auto save config$'), '自动保存配置'),
    (re.compile(r'^DAILY SUMMON$'), '每日召唤'),
    (re.compile(r'^PICK UP EMAIL$'), '收取邮件'),
    (re.compile(r'^COURTYARD AFFAIRS$'), '庭院事务'),
    (re.compile(r'^Image runtime initialized \((.*)$'), r'图像运行时已初始化 (\1'),
    (re.compile(r'^OCR \[(.+?)\] detected in (.+)$'), r'OCR [\1] 识别到 \2'),
    (re.compile(r'^\[LOGIN_ANIMATION_SKIP\]: No text detected in ROI$'), '[登录动画跳过]：ROI 内未检测到文字'),
    (re.compile(r'^\[LOGIN_ANIMATION_SKIP ([-\d.]+)s\] \[\]$'), r'[登录动画跳过 \1s] []'),
    (re.compile(r'^Page detect miss\[goto_page\]: scoped=(.+)$'), r'页面检测未命中[跳转页面]：范围=\1'),
    (re.compile(r'^Transition cannot reach (\S+): (\S+)->(\S+), penalty=([\d.]+)$'),
     r'无法到达 \1：\2->\3，代价=\4'),
]


class ZhLogFilter(logging.Filter):
    def filter(self, record):
        try:
            msg = record.getMessage()
            zh = msg
            for pat, rep in _RULES:
                zh = pat.sub(rep, zh)
            if zh != msg:
                record.msg = zh
                record.args = ()
        except Exception:
            pass
        return True


def install(logger):
    if not any(isinstance(f, ZhLogFilter) for f in logger.filters):
        logger.addFilter(ZhLogFilter())
