# This Python file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey
import re
import time

from module.atom.click import RuleClick
from module.atom.image import RuleImage
from module.atom.ocr import RuleOcr
from module.base.timer import Timer
from module.logger import logger

from tasks.GameUi.page import page_main, page_guild
from tasks.GameUi.game_ui import GameUi
from tasks.Component.Buy.buy import Buy
from tasks.WeeklyShop.assets import WeeklyShopAssets



class MallNavbar(GameUi, WeeklyShopAssets):

    def _enter_consignment(self):
        """
        进入寄售屋
        :return:
        """
        self.ui_click(self.I_MALL_CONSIGNMENT, self.I_MALL_CONSIGNMENT_CHECK)

    def _enter_scales(self):
        """
        进入密卷屋 蛇皮
        :return:
        """
        self.ui_click(self.I_MALL_SCCALES, self.I_MALL_SCCALES_CHECK)

    def _enter_bondlings(self):
        """
        进入契灵
        :return:
        """
        self._enter_scales()
        self.ui_click(self.I_MALL_BONDLINGS_SURE, self.I_MALL_BONDLINGS_ON)

    def _enter_sundry(self):
        """
        进入杂货铺
        :return:
        """
        self.ui_click(self.I_MALL_SUNDRY, self.I_MALL_SUNDRY_CHECK)

    def _enter_special(self) -> bool:
        """
        进入特殊
        :return:
        """
        self._enter_sundry()
        if self.appear(self.I_SIDE_CHECK_SPECIAL):
            logger.info('Already in special mall')
            return True
        pos = self.list_find(self.L_RM_NAVBAR, name='special', max_swipe=3)
        if pos and self.click_and_check(pos, 'RM_NAVBAR_SPECIAL', self.I_SIDE_CHECK_SPECIAL):
            return True
        if self._click_side_tab_by_ocr('特殊', 'RM_NAVBAR_SPECIAL', self.I_SIDE_CHECK_SPECIAL):
            return True
        return self.appear(self.I_SIDE_CHECK_SPECIAL)

    def _click_side_tab_by_ocr(self, label: str, control_name: str, check_rule: RuleImage) -> bool:
        """侧边栏标签图片匹配不到时的兜底：用 OCR 在右侧栏区域找分类文字再点。"""
        for keyword in (label, label[:1]):
            rule = RuleOcr(roi=(1178, 40, 100, 640), area=(1178, 40, 100, 640), mode="Full",
                           method="Default", keyword=keyword, name=f"rm_navbar_{label}")
            self.screenshot()
            boxed = rule.detect_and_ocr(self.device.image)
            texts = [getattr(b, "ocr_text", "") for b in boxed]
            logger.info(f'OCR navbar {label} keyword={keyword} texts={texts}')
            for b in boxed:
                if keyword in getattr(b, "ocr_text", ""):
                    x = (int(b.box[0][0]) + int(b.box[2][0])) // 2 + rule.roi[0]
                    y = (int(b.box[0][1]) + int(b.box[2][1])) // 2 + rule.roi[1]
                    logger.info(f'OCR navbar {label} -> click ({x},{y})')
                    if self.click_and_check((x, y), control_name, check_rule):
                        return True
                    break
        return False

    def click_and_check(self, pos, control_name, check_rule: RuleImage) -> bool:
        """
        点击并检查
        :param pos: 点击位置
        :param control_name: 控件名称
        :param check_rule: 检查规则
        :return: 是否点击并检查成功
        """
        if not pos:
            return False
        interval_timer = Timer(1.2)
        max_click_cnt = 5
        while max_click_cnt >= 0:
            self.screenshot()
            if self.appear(check_rule):
                return True
            if not interval_timer.started() or interval_timer.reached():
                self.device.click(x=pos[0], y=pos[1], control_name=control_name)
                max_click_cnt -= 1
                interval_timer.reset()
        return False

    def _enter_honor(self) -> bool:
        """
        进入荣誉 屋
        :return:
        """
        self._enter_sundry()
        if self.appear(self.I_SIDE_CHECK_HONOR):
            logger.info('Already in honor mall')
            return True
        pos = self.list_find(self.L_RM_NAVBAR, name=['honor', 'duel'], max_swipe=3)
        if pos and self.click_and_check(pos, 'RM_NAVBAR_HONOR', self.I_SIDE_CHECK_HONOR):
            return True
        if self._click_side_tab_by_ocr('荣誉', 'RM_NAVBAR_HONOR', self.I_SIDE_CHECK_HONOR):
            return True
        return self.appear(self.I_SIDE_CHECK_HONOR)

    def _enter_friendship(self):
        """
        友情点
        :return:
        """
        self._enter_sundry()
        if self.appear(self.I_SIDE_CHECK_FRIENDS):
            logger.info('Already in friendship mall')
            return True
        pos = self.list_find(self.L_RM_NAVBAR, name='friendship', max_swipe=3)
        if pos and self.click_and_check(pos, 'RM_NAVBAR_FRIENDSHIP', self.I_SIDE_CHECK_FRIENDS):
            return True
        if self._click_side_tab_by_ocr('友情', 'RM_NAVBAR_FRIENDSHIP', self.I_SIDE_CHECK_FRIENDS):
            return True
        return self.appear(self.I_SIDE_CHECK_FRIENDS)

    def _enter_medal(self):
        """
        勋章
        :return:
        """
        self._enter_sundry()
        if self.appear(self.I_SIDE_CHECK_MEDAL):
            logger.info('Already in medal mall')
            return True
        pos = self.list_find(self.L_RM_NAVBAR, name='medal', max_swipe=3)
        if pos and self.click_and_check(pos, 'RM_NAVBAR_MEDAL', self.I_SIDE_CHECK_MEDAL):
            return True
        if self._click_side_tab_by_ocr('勋章', 'RM_NAVBAR_MEDAL', self.I_SIDE_CHECK_MEDAL):
            return True
        return self.appear(self.I_SIDE_CHECK_MEDAL)

    def _enter_charisma(self):
        """
        魅力
        :return:
        """
        self._enter_sundry()
        if self.appear(self.I_SIDE_CHECK_CHARISMA):
            logger.info('Already in charisma mall')
            return True
        pos = self.list_find(self.L_RM_NAVBAR, name='charm', max_swipe=3)
        if pos and self.click_and_check(pos, 'RM_NAVBAR_CHARM', self.I_SIDE_CHECK_CHARISMA):
            return True
        if self._click_side_tab_by_ocr('魅力', 'RM_NAVBAR_CHARM', self.I_SIDE_CHECK_CHARISMA):
            return True
        return self.appear(self.I_SIDE_CHECK_CHARISMA)

    def back_mall(self):
        """
        返回商城
        :return:
        """
        self.ui_click(self.I_UI_BACK_YELLOW, self.I_CHECK_MALL)

    def mall_resource(self, index: int) -> int:
        """
        获取商城资源，
        :param index: 从左开始数
        :return:
        """
        match = {
            1: self.O_MALL_RESOURCE_1,
            2: self.O_MALL_RESOURCE_2,
            3: self.O_MALL_RESOURCE_3,
            4: self.O_MALL_RESOURCE_4,
            5: self.O_MALL_RESOURCE_5,
            6: self.O_MALL_RESOURCE_6,
        }
        self.screenshot()
        result = match[index].ocr(self.device.image)
        # match = re.search(r'\d+', result)
        # result = int(match.group())
        if not isinstance(result, int):
            logger.warning(f'Get mall resource {index} error, result: {result}')
        if result == 0:
            logger.warning(f'Get mall resource {index} error, result: {result}')
        return result

    def mall_check_money(self, index: int, least: int) -> bool:
        return self.mall_resource(index) >= least

if __name__ == '__main__':
    from module.config.config import Config
    from module.device.device import Device

    c = Config('oas1')
    d = Device(c)
    t = MallNavbar(c, d)

