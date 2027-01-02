# This file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey
import os
import random
import time
from time import sleep

from datetime import datetime, timedelta

from module.atom.image import RuleImage
from module.atom.ocr import RuleOcr
from module.base.timer import Timer
from module.exception import TaskEnd
from module.logger import logger
from tasks.ActivityCommon.assets import ActivityCommonAssets
from tasks.ActivityCommon.config import ActiveType, ModeType, NumberType
from tasks.Component.GeneralBattle.config_general_battle import GeneralBattleConfig
from tasks.Component.GeneralBattle.general_battle import GeneralBattle
from tasks.Component.SwitchSoul.switch_soul import SwitchSoul, switch_parser
from tasks.GameUi.game_ui import GameUi
from tasks.GameUi.page import page_main, page_shikigami_records
from tasks.GlobalGame.assets import GlobalGameAssets
from tasks.Restart.assets import RestartAssets


class Challenge(GameUi, SwitchSoul, GeneralBattle, ActivityCommonAssets):
    """ 活动爬塔（通用模板识别版，移植自 yysxxx ActivityCommon） """
    SoulsFUll = False
    fire = None
    each_limit_second = 0
    challenge_folder = "./tasks/ActivityCommon/挑战"
    temp_folder = "./tasks/ActivityCommon/临时"
    temp_challenge_templates = []
    _challenge_templates = []
    _explore_fire = None
    active_type = ActiveType.battle

    def _load_image_template(self, image_folder, threshold=0.8,
                             roi_front=(0, 0, 1280, 720), roi_back=(0, 0, 1280, 720)):
        """扫描目录加载图片模板为 RuleImage 列表。"""
        image_templates = []
        try:
            for filename in os.listdir(image_folder):
                if not filename.lower().endswith(('.png', '.bmp', '.jpg', '.jpeg')):
                    continue
                file_path = os.path.join(image_folder, filename)
                image_rule = RuleImage(
                    roi_front=roi_front,
                    roi_back=roi_back,
                    threshold=threshold,
                    method="Template matching",
                    file=file_path,
                )
                image_templates.append(image_rule)
        except Exception as e:
            logger.error(f"加载图片模板异常: {e}, 返回[]")
        logger.info(f"模板数:{len(image_templates)}")
        return image_templates

    def _check_first_priority_task(self):
        """若存在比当前任务优先级更高的待执行任务，则结束当前任务。"""
        self.config.update_scheduler()
        current_priority = self.config.task.priority
        for task_obj in self.config.pending_task:
            if task_obj.priority < current_priority:
                logger.warning(f"⚡ 检测到更高优先级任务: {task_obj.command}")
                raise TaskEnd

    def run_config(self, config):
        battle_active_type = config.activity_common_config.active_type
        self.active_type = battle_active_type
        goto_challenge_folder = f"./tasks/ActivityCommon/{battle_active_type}"

        # 加载进入挑战界面图片列表
        # 入口模板阈值 0.84：庭院右侧的活动栏切换按钮（刷新）在 0.87 左右必须能点到
        goto_challenge_templates = self._load_image_template(goto_challenge_folder, threshold=0.84)
        # 加载挑战图片列表
        challenge_templates = self._load_image_template(
            self.challenge_folder, roi_front=(1100, 540, 170, 170), roi_back=(819, 471, 457, 244))
        self._challenge_templates = challenge_templates
        self._explore_fire = next((t for t in challenge_templates if t.name == '战斗'), None)
        self.temp_challenge_templates = self._load_image_template(self.temp_folder, threshold=0.8)

        logger.hr(f"开始 {battle_active_type} 任务", 2)

        # 切换御魂
        if config.switch_soul_config.enable:
            self.goto_page(page_shikigami_records)
            self.run_switch_soul(config.switch_soul_config.switch_group_team)
        if config.switch_soul_config.enable_switch_by_name:
            self.goto_page(page_shikigami_records)
            self.run_switch_soul_by_name(config.switch_soul_config.group_name,
                                         config.switch_soul_config.team_name)

        # 跳转到活动挑战页面
        self.goto_challenge(config, goto_challenge_templates, challenge_templates)

        # 开始战斗流程
        self.start_battle(config)

        if config.activity_common_config.active_souls_clean:
            self.set_next_run(task='SoulsTidy', success=False, finish=False, target=datetime.now())

        self.push_notify(f"✅ {battle_active_type} 挑战完成")
        self.set_next_run(task='ActivityCommon', success=True)
        raise TaskEnd

    def enter_battle(self):
        """进入战斗
        :return: True:进入成功 False:进入失败
        """
        logger.info("准备进入战斗")
        click_cnt, max_click = 0, random.randint(4, 6)
        start_time = time.time()
        while True:
            self.screenshot()
            if self.is_in_battle(False):
                return True
            if click_cnt >= max_click or time.time() - start_time > 20:
                return False
            if self.appear_then_click(self.fire, interval=1):  # 挑战按钮
                self.device.stuck_record_clear()
                click_cnt += 1
                continue
            for template in self.temp_challenge_templates:
                if self.appear_then_click(template, interval=1):
                    continue
            if self.appear_then_click(GlobalGameAssets.I_UI_BACK_RED, interval=1):  # ❌号
                continue

    def start_battle(self, config):
        limit_time = config.activity_common_config.limit_time
        enable = config.activity_common_config.enable
        if enable:
            # 限制次数
            self.limit_count = config.activity_common_config.limit_count
            # 限制时间
            self.limit_time = timedelta(hours=limit_time.hour, minutes=limit_time.minute,
                                        seconds=limit_time.second)
        # 每场战斗限制秒数
        self.each_limit_second = config.activity_common_config.each_limit_second

        # 切换预设的队伍上阵（要求是在不锁定队伍时的情况下）
        preset_enable = config.switch_soul_config.preset_enable
        if preset_enable:
            preset_group, preset_team = switch_parser(config.switch_soul_config.switch_group_team)
            general_battle_config = GeneralBattleConfig(
                lock_team_enable=False,
                preset_enable=True,
                preset_group=max(1, min(7, preset_group)),
                preset_team=max(1, min(5, preset_team)),
            )
        else:
            general_battle_config = GeneralBattleConfig(lock_team_enable=False, preset_enable=False)

        while True:
            if enable:
                if datetime.now() - self.start_time > self.limit_time:
                    self.push_notify(f"{self.limit_time} 时间限制已到，结束任务")
                    break
                if self.current_count >= self.limit_count:
                    self.push_notify(f"{self.limit_count} 次数限制已到，结束任务")
                    break
            # 判断是否有更高优先级任务，去执行新任务
            if config.activity_common_config.enable_check_first_priority_task:
                self._check_first_priority_task()
            # 是否判断门票次数 OCR 识别
            if config.check_battle_config.enable:
                if self.check_battle(config):
                    break
            # 绮想之夜：奖励弹窗→评审成功→趣味问答→评审挑战→答题入口
            if self.active_type == ActiveType.explore:
                if self.ui_reward_appear_click():
                    continue
                if self.explore_close_review():
                    continue
                if self.appear(self.I_EXPLORE_QUIZ_CONFIRM):
                    self.explore_quiz_solve()
                    continue
                if self.explore_try_review(general_battle_config):
                    continue
                if self.explore_try_quiz():
                    continue
            # 进入战斗
            if not self.enter_battle():
                break
            # 开始战斗
            self.run_general_battle(general_battle_config)

    def explore_close_review(self) -> bool:
        """绮想之夜：出现“评审成功”遮罩时点击空白处关闭。"""
        self.screenshot()
        if not self.appear(self.I_EXPLORE_REVIEW_WIN):
            return False
        logger.info("评审成功，点击空白处关闭")
        for _ in range(5):
            self.screenshot()
            if not self.appear(self.I_EXPLORE_REVIEW_WIN):
                logger.info("评审成功已关闭")
                sleep(0.5)
                return True
            self.device.click(640, 400)
            sleep(0.8)
        logger.warning("评审成功遮罩未能关闭")
        return True

    def explore_try_review(self, general_battle_config) -> bool:
        """绮想之夜：进度满后自动进入评审挑战页（有“挑战”按钮），完成评审。"""
        self.screenshot()
        target = None
        for template in self._challenge_templates:
            if template.name == '战斗':
                continue
            if template.match(self.device.image):
                target = template
                break
        if target is None:
            return False
        logger.hr("进入评审挑战", 2)
        self.appear_then_click(target, interval=0.5)
        timer = Timer(12)
        timer.start()
        entered = False
        while not timer.reached():
            self.screenshot()
            if self.is_in_battle(False):
                entered = True
                break
            sleep(0.2)
        if not entered:
            logger.warning("评审挑战未能进入战斗")
            return True
        self.run_general_battle(general_battle_config)
        self.explore_close_review()
        if self._explore_fire is not None:
            self.fire = self._explore_fire
        return True

    def explore_quiz_solve(self) -> bool:
        """绮想之夜 趣味问答：逐一点选项+确认答案（答错变灰后继续下一个），答对后关闭奖励。"""
        logger.hr("趣味问答", 2)
        tried = []
        for _ in range(10):
            self.screenshot()
            if self.appear(self.I_UI_REWARD, threshold=0.6):
                timer = Timer(6)
                timer.start()
                while not timer.reached():
                    self.screenshot()
                    if not self.appear(self.I_UI_REWARD, threshold=0.6):
                        break
                    self.ui_reward_appear_click()
                    sleep(0.5)
                logger.info("答题奖励已关闭")
                return True
            if not self.appear(self.I_EXPLORE_QUIZ_CONFIRM):
                sleep(0.5)
                continue
            matches = self.I_EXPLORE_QUIZ_OPTION.match_all_any(
                self.device.image, roi=[300, 250, 500, 300], threshold=0.8, nms_threshold=0.3)
            target = None
            for score, x, y, w, h in sorted(matches, key=lambda m: m[2]):
                if any(abs(y - ty) < 40 for ty in tried):
                    continue
                target = (x, y)
                break
            if target is None:
                logger.warning("答题：没有可点的选项了")
                break
            x, y = target
            tried.append(y)
            logger.info(f"选择第{len(tried)}个选项")
            self.device.click(x + 60, y + 30)
            sleep(0.8)
            self.screenshot()
            if self.appear(self.I_EXPLORE_QUIZ_CONFIRM):
                self.click(self.I_EXPLORE_QUIZ_CONFIRM, interval=0.5)
            sleep(1.5)
        logger.warning("趣味问答未能完成")
        return False

    def explore_try_quiz(self) -> bool:
        """绮想之夜：主页按钮变为“答题”时点击进入趣味问答并完成。"""
        self.screenshot()
        if self.appear(self.fire):
            return False
        clicked = self.ocr_appear_click(self.O_EXPLORE_QUIZ_BTN, interval=1)
        if not clicked:
            clicked = self.appear_then_click(self.I_EXPLORE_QUIZ_BTN, interval=1)
        if not clicked:
            return False
        logger.hr("点击答题，进入趣味问答", 2)
        timer = Timer(8)
        timer.start()
        opened = False
        while not timer.reached():
            self.screenshot()
            if self.appear(self.I_EXPLORE_QUIZ_CONFIRM):
                opened = True
                break
            sleep(0.3)
        if not opened:
            logger.warning("未出现趣味问答界面")
            return False
        self.explore_quiz_solve()
        return True

    def check_battle(self, config):
        """OCR 检测门票/战斗次数是否达到限制。"""
        con = config.check_battle_config
        roi = tuple(map(int, con.ocr_number_roi.split(',')))
        mode = con.ocr_number_mode
        limit_ocr_number = con.limit_ocr_number
        number_type = con.number_type
        O_NUMBER = RuleOcr(roi=roi, area=roi, mode=mode.value, method="Default", keyword="", name="number")

        logger.info(f"RuleOcr(roi={roi}, area={roi}, mode='{mode.value}', method=\"Default\", keyword=\"\", name=\"number\")")
        self.wait_until_stable(
            self.fire,
            timer=Timer(limit=0.5, count=2),
            timeout=Timer(2, count=10)
        )

        if mode == ModeType.DigitCounter:
            cu, res, total = O_NUMBER.ocr(self.device.image)
            if 0 < total == cu + res:
                should_notify = False
                if number_type == NumberType.Ticket:
                    if cu <= limit_ocr_number:
                        should_notify = True
                elif number_type == NumberType.Battle:
                    if cu >= limit_ocr_number:
                        should_notify = True

                if should_notify:
                    self.push_notify(content=f"限制{limit_ocr_number}次已完成: {cu}/{total}")
                    return True
        return False

    def goto_challenge(self, config, goto_challenge_templates, challenge_templates):
        """跳转到活动挑战页面：依靠图片模板导航。"""
        try:
            self.goto_page(page_main)
        except Exception as error:
            logger.warning(f"前往庭院失败: {error}")

        start = time.time()
        while True:
            logger.info("开始进入挑战界面")
            self.screenshot()

            # 获得奖励
            if self.ui_reward_appear_click():
                continue
            # 误点聊天频道会自动关闭
            if self.appear_then_click(RestartAssets.I_HARVEST_CHAT_CLOSE):
                continue

            # 点击进入挑战页面的入口模板
            clicked = False
            for target in goto_challenge_templates:
                if self.appear_then_click(target, interval=1.5):
                    clicked = True
                    break
            if clicked:
                sleep(1)
                continue

            # 在挑战区域找挑战按钮
            for target in challenge_templates:
                if target.match(self.device.image):
                    logger.hr("已在挑战界面", 2)
                    self.fire = target
                    return

            # 绮想之夜：主页右下角按钮可能是“答题”，此时也说明已到绮想之夜页面
            if self.active_type == ActiveType.explore and self._explore_fire is not None:
                if self.appear(self.I_EXPLORE_QUIZ_CONFIRM) or self.appear(self.I_EXPLORE_QUIZ_BTN) \
                        or self.ocr_appear(self.O_EXPLORE_QUIZ_BTN):
                    logger.hr("已在挑战界面（答题/绮想之夜）", 2)
                    self.fire = self._explore_fire
                    return

            if time.time() - start > 180:
                logger.warning("进入活动挑战界面超时（180秒），结束任务；请确认活动入口和模板")
                raise TaskEnd
