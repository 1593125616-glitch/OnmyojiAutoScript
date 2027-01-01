# This Python file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey
import re
import time
from time import sleep

from module.exception import TaskEnd
from module.logger import logger
from module.base.timer import Timer

from tasks.GameUi.game_ui import GameUi
from tasks.GameUi.page import (
    page_main,
    page_area_boss,
    page_secret_zones,
    page_summon,
    page_guild,
    random_click,
)
from tasks.WeeklyTrifles.assets import WeeklyTriflesAssets
from tasks.WeeklyTrifles.page import page_shikigami_share, page_touch_fish


class ScriptTask(GameUi, WeeklyTriflesAssets):

    def run(self):
        con = self.config.weekly_trifles.trifles
        steps = (
            (con.share_collect, '图鉴分享', self._share_collect),
            (con.share_area_boss, '地鬼分享', self._share_area_boss),
            (con.share_secret, '秘闻分享', self._share_secret),
        )
        for enabled, name, func in steps:
            if not enabled:
                continue
            try:
                func()
            except Exception as error:
                # 分享只是每周琐事的一部分，任何分享异常都不应中断后续任务
                logger.warning(f'{name} 失败，跳过: {error}')
                if not self.device.app_is_running():
                    self._bring_game_back()
        if con.save_touch_fish:
            self._save_touch_fish()
        if con.broken_amulet:
            self._broken_amulet(con.broken_amulet)

        self.set_next_run(task='WeeklyTrifles', success=True, finish=True)
        raise TaskEnd('WeeklyTrifles')

    def _bring_game_back(self, timeout: float = 20) -> bool:
        """把被分享拉起的微信切走，让游戏重新回到虚拟屏前台。"""
        try:
            self.device.app_start()
        except Exception as error:
            logger.warning(f'切回游戏失败: {error}')
        timer = Timer(timeout)
        timer.start()
        while not timer.reached():
            if self.device.app_is_running():
                logger.info('已切回游戏')
                return True
            sleep(0.5)
        logger.warning('切回游戏超时')
        return False

    def _share_click_until(self, click_rule, qr_rule, timeout: float = 10.0) -> str:
        """点击分享入口并等待结果：qr 游戏内二维码 / external 微信被拉起 / reward / timeout。"""
        timer = Timer(timeout)
        timer.start()
        while not timer.reached():
            if not self.device.app_is_running():
                return 'external'
            try:
                self.screenshot()
            except Exception as error:
                if not self.device.app_is_running():
                    return 'external'
                logger.warning(f'分享截图异常，跳过: {error}')
                return 'timeout'
            if self.appear(qr_rule):
                return 'qr'
            if self.ui_reward_appear_click():
                return 'reward'
            if self.appear_then_click(click_rule, interval=1.5):
                continue
            sleep(0.2)
        return 'timeout'

    def _return_from_external_share(self) -> bool:
        """微信被拉起后切回游戏，并领取分享奖励。"""
        logger.warning('分享拉起外部微信，切回游戏')
        if not self._bring_game_back():
            return False
        sleep(1)
        timer = Timer(8)
        timer.start()
        while not timer.reached():
            try:
                self.screenshot()
            except Exception as error:
                if not self.device.app_is_running():
                    if not self._bring_game_back():
                        return False
                    continue
                logger.warning(f'返回游戏后截图异常: {error}')
                return False
            if self.ui_reward_appear_click():
                logger.info('Get reward')
                return True
            sleep(0.3)
        logger.warning('No share reward after returning from WeChat')
        return False

    def _virtual_display_id(self):
        """读取 OASA 虚拟屏的逻辑 displayId。"""
        try:
            output = self.device.adb_shell(['dumpsys', 'display'])
        except Exception as error:
            logger.warning(f'读取虚拟屏 displayId 失败: {error}')
            return None
        match = re.search(r"type=VIRTUAL[^}]*displayId=(\d+)", output)
        return int(match.group(1)) if match else None

    def _top_activity_on_display(self, display_id: int) -> str:
        try:
            output = self.device.adb_shell(['dumpsys', 'activity', 'activities'])
        except Exception as error:
            logger.warning(f'读取前台页面失败: {error}')
            return ''
        marker = f'Display #{display_id} '
        index = output.find(marker)
        if index < 0:
            return ''
        section = output[index:]
        next_index = section.find('\nDisplay #', 1)
        if next_index > 0:
            section = section[:next_index]
        match = re.search(r'topResumedActivity=ActivityRecord\{[^}]*?\s([A-Za-z0-9_.]+/[A-Za-z0-9_.$]+)', section)
        return match.group(1) if match else ''

    def _display_tap(self, display_id: int, x: int, y: int) -> bool:
        """在虚拟屏上注入点击（游戏不在前台时，桥接触控会被拒绝，这里走 cmd input）。"""
        try:
            self.device.adb_shell(['cmd', 'input', '-d', str(display_id), 'tap', str(int(x)), str(int(y))])
            return True
        except Exception as error:
            logger.warning(f'虚拟屏点击失败: {error}')
            return False

    def _wait_game_foreground(self, timeout: float = 12) -> bool:
        timer = Timer(timeout)
        timer.start()
        while not timer.reached():
            if self.device.app_is_running():
                return True
            sleep(0.3)
        return False

    def _share_moments_and_cancel(self) -> bool:
        """手机端朋友圈分享：等微信发表页 → 取消 → 不保留 → 等游戏回前台领奖。"""
        display_id = self._virtual_display_id()
        if display_id is None:
            logger.warning('未找到虚拟屏 displayId，无法操作微信界面')
            return False
        # 等待微信被拉起（游戏不再处于前台）
        timer = Timer(8)
        timer.start()
        left_game = False
        while not timer.reached():
            if not self.device.app_is_running():
                left_game = True
                break
            sleep(0.3)
        if not left_game:
            logger.warning('点击朋友圈后未检测到微信被拉起')
            return False
        # 等待微信朋友圈发表页
        timer = Timer(12)
        timer.start()
        editor = False
        while not timer.reached():
            if 'SnsUploadUI' in self._top_activity_on_display(display_id):
                editor = True
                break
            sleep(0.5)
        if not editor:
            logger.warning('微信朋友圈发表页未出现')
            return False
        # 取消 → 不保留，最多重试 3 次（偶尔第一次点击未生效）
        for _ in range(3):
            # 左上角“取消”
            self._display_tap(display_id, 85, 72)
            logger.info('点击微信取消')
            sleep(1.2)
            # 弹窗“不保留”
            self._display_tap(display_id, 400, 488)
            logger.info('点击不保留')
            if self._wait_game_foreground(6):
                break
            if 'SnsUploadUI' not in self._top_activity_on_display(display_id):
                if self._wait_game_foreground(4):
                    break
        else:
            logger.warning('取消分享后游戏未回到前台')
            self._bring_game_back()
            return False
        sleep(1.5)
        # 游戏收到分享成功回调后可能弹出奖励
        timer = Timer(5)
        timer.start()
        while not timer.reached():
            try:
                self.screenshot()
            except Exception:
                break
            if self.ui_reward_appear_click():
                logger.info('Get reward')
                break
            sleep(0.3)
        return True

    def click_share(self, wechat) -> bool:
        """
        点击分享
        :param wechat:
        :return:
        """
        result = self._share_click_until(wechat, self.I_WT_QR_CODE, timeout=10)
        if result == 'external':
            return self._return_from_external_share()
        if result != 'qr':
            logger.warning('Share QR not appear, maybe already shared')
            return False
        logger.info('Click share')
        get_timer = Timer(7)
        get_timer.start()
        while 1:
            self.screenshot()
            if self.ui_reward_appear_click():
                logger.info('Get reward')
                return True
            if self.appear_then_click(
                self.I_WT_QR_CODE, self.C_WT_WECHAT, interval=4.8
            ):
                continue
            if get_timer.reached():
                logger.warning('Share timeout. The reward may have been obtained')
                return False

    def _save_touch_fish(self):
        """
        惠比寿的摸鱼行动
        :return:
        """
        logger.hr('Touch fish start')
        self.goto_page(page_guild)
        # 防止入口被折叠
        while 1:
            # 等个折叠窗口展开动画
            sleep(1)
            self.screenshot()
            if self.appear_then_click(self.I_WT_OPEN_FOLD_WINDOW):
                continue
            if self.appear(self.I_WT_FOLD_WINDOW):
                break
        # 保存次数，后续做了也会邮件返还福运御守
        self.goto_page(page_touch_fish)
        self.screenshot()
        if self.appear(self.I_WT_SAVE_ALL):
            _, cu_tickts, _ = self.O_WT_LUCKY_TICKETS.ocr(self.device.image)
            cost_tickts = self.O_WT_SAVE_COST.ocr(self.device.image)
            get_timer = Timer(7)
            get_timer.start()
            while 1:
                sleep(0.5)
                self.screenshot()
                if self.appear(self.I_WT_LAST_SAVE):
                    self.click(
                        random_click(ltrb=(True, False, False, False)), interval=1.5
                    )
                    continue
                if self.appear_then_click(self.I_WT_HAPPY_GET):
                    continue
                if cu_tickts >= cost_tickts:
                    self.appear_then_click(self.I_WT_SAVE_ALL)
                    cu_tickts = 0
                    continue
                if self.appear_then_click(self.I_WT_TF_CONFIRM):
                    continue
                if self.appear(self.I_WT_TF_SAVE_SUCCESS) and not self.appear(
                    self.I_WT_SAVE_ALL
                ):
                    logger.info('Touch fish save success')
                    break
                if cu_tickts < cost_tickts:
                    logger.warning('Touch fish tickts not enough, exit!')
                    break
                if get_timer.reached():
                    logger.warning('Touch fish timeout, exit!')
                    break
        logger.hr('Touch fish finished')
        self.goto_page(page_main)

    def _share_collect(self):
        """
        图鉴分享
        :return:
        """
        logger.hr('Share collect')
        self.goto_page(page_shikigami_share)
        # 手机端优先走朋友圈：点朋友圈→微信发表页取消→不保留，游戏收到成功回调才会发奖励
        self.screenshot()
        if self.appear(self.I_WT_COLLECT_MOMENTS):
            logger.info('点击朋友圈分享')
            self.appear_then_click(self.I_WT_COLLECT_MOMENTS, interval=1.2)
            if self._share_moments_and_cancel():
                self.goto_page(page_main)
                return
        # 电脑/模拟器端：游戏内二维码分享；或手机端朋友圈流程失败时的兜底
        result = self._share_click_until(
            self.I_WT_COLLECT_WECHAT, self.I_WT_COLLECT_QR_CODE, timeout=8
        )
        if result == 'external':
            self._return_from_external_share()
            self.goto_page(page_main)
            return
        if result != 'qr':
            logger.info('Not appear qr code, maybe already shared, skip')
            self.goto_page(page_main)
            return
        logger.info('Click share')
        get_timer = Timer(3)
        get_timer.start()
        while 1:
            self.screenshot()

            if self.ui_reward_appear_click():
                logger.info('Get reward')
                break

            if self.appear_then_click(
                self.I_WT_COLLECT_QR_CODE, self.C_WT_WECHAT, interval=0.8
            ):
                continue
            if get_timer.reached():
                logger.warning('Share timeout. The reward may have been obtained')
                break
        self.goto_page(page_main)

    def _share_area_boss(self):
        """
        地鬼分享
        :return:
        """
        logger.hr('Share area boss')
        self.goto_page(page_area_boss)

        # 一路进去
        obtained = False
        while 1:
            self.screenshot()
            if self.appear(self.I_WT_AB_WECHAT):
                break
            if self.appear(self.I_WT_NO_DAY):
                obtained = True
                break
            if self.click(self.C_WT_AB_CLICK, interval=1):
                continue
            if self.appear_then_click(self.I_WT_DAY_BATTLE, interval=2):
                continue
            if self.appear_then_click(self.I_WT_SHARE_AB, interval=1):
                continue
        # 再次检查一次这周有没有领取
        time.sleep(1)
        self.screenshot()
        if not self.appear(self.I_WT_AB_JADE):
            logger.warning('This week has been obtained')
            obtained = True
        if not obtained:
            # 点击分享
            self.click_share(self.I_WT_AB_WECHAT)
        self.goto_page(page_main)

    def _share_secret(self):
        """
        秘闻分享
        :return:
        """
        logger.hr('Share secret')
        self.goto_page(page_secret_zones)
        # 一路进去
        valid = False
        while 1:
            self.screenshot()
            if self.appear(self.I_WT_SE_WECHAT):
                self.wait_until_stable(self.I_WT_SE_WECHAT, skip_first_screenshot=True)
                break
            if self.appear_then_click(self.I_WT_ENTER_SE, interval=1):
                continue
            if self.appear_then_click(self.I_WT_SE_SHARE, interval=5):
                valid = True
                continue
            if self.appear(self.I_WT_SE_RANK) and (not valid):
                # 如果出现排名但是没有出现分享，那就是还没打，退出
                self.wait_until_stable(self.I_WT_SE_SHARE, skip_first_screenshot=True)
                if self.appear(self.I_WT_SE_SHARE):
                    continue
                logger.warning('This week has not been obtained')
                self.goto_page(page_main)
                return
        logger.info('Enter secret')
        # 判断是否已经领取
        self.screenshot()
        obtained = False
        if not self.appear(self.I_WT_SE_JADE):
            obtained = True
            logger.warning('This week has been obtained')
        # 点击分享
        if not obtained:
            self.click_share(self.I_WT_SE_WECHAT)
        # 返回
        self.goto_page(page_main)

    def _broken_amulet(self, dest_num: int):
        """

        :param dest_num:
        :return:
        """

        def exit_amulet():
            while True:
                self.screenshot()
                if self.appear(self.I_BM_ENTER, interval=0.6):
                    break
                if self.appear_then_click(self.I_BM_CONFIRM, interval=1):
                    continue
                self.click(random_click(ltrb=(False, False, True, False)), interval=1.5)
            logger.info('Exit broken amulet')

        logger.hr('Broken amulet')
        self.goto_page(page_summon)
        self.screenshot()
        real_num = self.O_BA_AMOUNT_1.ocr(self.device.image)
        if real_num <= 0:
            logger.warning('No broken amulet')
            return
        logger.info(f'Broken amulet: {real_num}')
        count = 0
        self.wait_until_appear(self.I_BM_ENTER)
        logger.info('Enter broken amulet')
        while count < dest_num:
            self.screenshot()
            real_num = self.O_BA_AMOUNT_1.ocr(self.device.image)
            if real_num <= 0:
                exit_amulet()
                return
            if self.appear_then_click(
                self.I_BM_ENTER, interval=1
            ) or self.appear_then_click(self.I_BM_AGAIN, interval=1):
                sleep(0.4)  # 等待动画开始
                timeout_timer = Timer(5).start()
                # 随机点击直到再次召唤出现或者超时
                while not timeout_timer.reached():
                    if not self.click(random_click(), interval=0.8):
                        self.device.click_record_clear()
                        continue
                    self.screenshot()
                    if self.appear(self.I_BM_AGAIN, interval=0.8):
                        break
                else:
                    logger.warning(
                        f'Wait for again timeout:Count[{count}], Remain[{real_num}]'
                    )
                    exit_amulet()
                    return
            else:
                # 既没有出现召唤破碎符咒也没有出现再次召唤, 则退出(一般不会出现这种情况, 只是为了异常处理)
                exit_amulet()
                return
            x_10, _, _, _ = self.O_BA_TIMES.ocr(self.device.image, '10次')
            x_50, _, _, _ = self.O_BA_TIMES.ocr(self.device.image, '50次')
            self.I_BMT_CHECK.match(
                self.device.image, frame_id=self.device.image_frame_id
            )
            x_check, y_check, width_check, height_check = self.I_BMT_CHECK.roi_front
            selected_10 = min(abs(x_10 - x_check), abs(x_50 - x_check)) == abs(
                x_10 - x_check
            )
            logger.info(f'Current selected {"10" if selected_10 else "50"} amulet')
            count += 10 if selected_10 else 50
            logger.info(f'Broken amulet:Count[{count}], Remain[{real_num}]')
            # 一次50票不超过限制且当前选择的是10票则切换50票
            if count + 50 < dest_num and selected_10:
                logger.hr('Switch to 50 amulet')
                self.device.click(
                    x=x_50 - width_check // 2,
                    y=y_check + height_check // 2,
                    control_name='Click_50',
                )
                self.device.click_record_clear()
            # 一次50票会超过限制且当前选择的是50票则切换10票
            if count + 50 >= dest_num and not selected_10:
                logger.hr('Switch to 10 amulet')
                self.device.click(
                    x=x_10 - width_check // 2,
                    y=y_check + height_check // 2,
                    control_name='Click_10',
                )
                self.device.click_record_clear()
        # 正常结束且还有票, 则执行一次退出
        exit_amulet()


if __name__ == '__main__':
    from module.config.config import Config
    from module.device.device import Device

    c = Config('oas1')
    d = Device(c)
    t = ScriptTask(c, d)
    t.screenshot()
    t.run()
