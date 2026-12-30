# This Python file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey
import time

import random
import re

from module.logger import logger
from module.atom.image import RuleImage
from tasks.GameUi.default_pages import page_shirin

from tasks.GameUi.page import page_main, page_guild
from tasks.GameUi.game_ui import GameUi
from tasks.Component.Buy.buy import Buy
from tasks.WeeklyShop.assets import WeeklyShopAssets
from tasks.WeeklyShop.config import GuildStore, GuildProcurement
from tasks.WeeklyShop.page import page_guild_store, page_guild_procurement


class Guild(Buy, GameUi, WeeklyShopAssets):

    def _default_detect_categories(self) -> set[str]:
        categories = super()._default_detect_categories()
        categories.add("guild")
        return categories

    def execute_guild(self, con: GuildStore = None):
        if not con.enable:
            return
        logger.hr('Start guild', 1)
        self.goto_page(page_guild_store)
        logger.info('Enter guild store success')
        time.sleep(0.5)
        swipe_cnt, max_swipe = 0, random.randint(3, 5)
        mystery_ret, scrap_ret, skin_ret, gift_ret = False, False, False, False
        fl_ret, exp_ret, yuhun_ret = False, False, False
        while swipe_cnt <= max_swipe:
            self.screenshot()
            if con.honor_gift and self.appear(self.I_GUILD_HONOR_GIFT, interval=1.5) and not gift_ret:  # 功勋礼包
                gift_ret = self._guild_honor_gift()
            if con.guild_fl and self.appear(self.I_FL, interval=1.5) and not fl_ret:  # 风铃（电脑版新增）
                fl_ret = self._guild_fl()
            if con.guild_exp and self.appear(self.I_EXP, interval=1.5) and not exp_ret:  # 经验御札（电脑版新增）
                exp_ret = self._guild_exp()
            if con.guild_yuhun and self.appear(self.I_YUHUN, interval=1.5) and not yuhun_ret:  # 随机六星御魂（电脑版新增）
                yuhun_ret = self._guild_yuhun()
            if con.mystery_amulet and self.appear(self.I_GUILD_BLUE, interval=1.5) and not mystery_ret:  # 蓝票
                mystery_ret = self._guild_mystery_amulet()
            if con.black_daruma_scrap and self.appear(self.I_GUILD_SCRAP, interval=1.5) and not scrap_ret:  # 黑碎
                scrap_ret = self._guild_black_daruma_scrap()
            if con.skin_ticket and self.appear(self.I_GUILD_SKIN, interval=1.5) and not skin_ret:  # 皮肤券
                skin_ret = self._guild_skin_ticket()
            self.swipe(self.S_GUILD_STORE, interval=1.5)
            time.sleep(2)
            logger.attr(max_swipe - swipe_cnt, 'remain swipe times')
            swipe_cnt += 1
        # 回去
        self.goto_page(page_shirin)

    def _guild_fl(self):
        # 风铃（电脑版需要买两次）
        logger.hr('Guild wind chime', 2)
        self.screenshot()
        number = self.check_remain(self.I_FL)
        if number == 0:
            logger.warning('No wind chime can buy')
            return False
        self.buy_more(self.I_FL)
        time.sleep(0.5)
        self.buy_more(self.I_FL)
        time.sleep(0.5)
        return True

    def _guild_exp(self):
        # 经验御札
        logger.hr('Guild exp scroll', 2)
        self.screenshot()
        number = self.check_remain(self.I_EXP)
        if number == 0:
            logger.warning('No exp scroll can buy')
            return False
        self.buy_more(self.I_EXP)
        time.sleep(0.5)
        return True

    def _guild_yuhun(self):
        # 随机六星御魂
        logger.hr('Guild random 6-star soul', 2)
        self.screenshot()
        number = self.check_remain(self.I_YUHUN)
        if number == 0:
            logger.warning('No 6-star soul can buy')
            return False
        self.buy_more(self.I_YUHUN)
        time.sleep(0.5)
        return True

    def execute_guild_procurement(self, con: GuildProcurement):
        # 寮内采办（电脑版有，手机版原版没有）
        if not con.enable:
            return
        logger.hr('Start guild procurement', 1)
        self.goto_page(page_guild_procurement)
        logger.info('Enter guild procurement success')
        time.sleep(0.5)
        if con.buy_lottery_box:
            item_info = {
                'name': 'lottery box',
                'image': self.I_LOTTERY_BOX,
                'cost': 0,
                'buy_method': 'buy_lottery_box',
                'check_image': self.I_LOTTERY_BOX_BUY
            }
            self._guild_item_purchase(item_info)
        self.goto_page(page_shirin)

    def _guild_item_purchase(self, item_info: dict):
        """通用公会商店购买（移植自电脑版），支持滚动查找、剩余数量检查"""
        name = item_info.get('name', '')
        image = item_info.get('image')
        cost = item_info.get('cost', 0)
        buy_method = item_info.get('buy_method', 'buy_more')
        check_image = item_info.get('check_image')
        confirm_image = item_info.get('confirm_image')
        double_buy = item_info.get('double_buy', False)
        buy_count = item_info.get('buy_count', 1)

        logger.hr(f'Start buy {name}', 3)
        self.screenshot()
        if cost > 0 and not self.buy_check_money(self.O_GUILD_TOTAL, cost):
            return False

        swipe_down = True
        swipe_count = 0
        result = False
        while 1:
            self.screenshot()
            if image.match(self.device.image):
                result = True
                break
            if swipe_count >= 3:
                break
            if self.appear(self.I_GUILD_STORE_END):
                swipe_down = False
                swipe_count += 1
            if self.appear(self.I_GUILD_STORE_TOP):
                swipe_down = True
            if swipe_down and self.swipe(self.S_GUILD_STORE_DOWN, interval=1.5):
                continue
            if not swipe_down and self.swipe(self.S_GUILD_STORE_UP, interval=1.5):
                continue

        if not result:
            logger.warning(f'Not found {name}')
            return False

        number = self.check_remain(image)
        if number == 0:
            logger.warning(f'{name} remain number is 0')
            return False

        if buy_method == 'buy_one':
            for _ in range(buy_count):
                self.buy_one(image, check_image)
                time.sleep(0.5)
        elif buy_method == 'buy_lottery_box':
            self.buy_lottery_box(image, check_image, confirm_image)
            time.sleep(0.5)
        else:
            for _ in range(buy_count):
                self.buy_more(image)
                time.sleep(0.5)

        if double_buy:
            time.sleep(0.5)
            self.buy_more(image)
            time.sleep(0.5)
        return True

    def _guild_honor_gift(self):
        # 功勋礼包
        logger.hr('Guild honor gift', 2)
        self.screenshot()
        if not self.buy_check_money(self.O_GUILD_TOTAL, 210):
            return False
        number = self.check_remain(self.I_GUILD_HONOR_GIFT)
        if number == 0:
            logger.warning('No mystery amulet can buy')
            return False
        self.buy_more(self.I_GUILD_HONOR_GIFT)
        time.sleep(0.5)
        return True

    def _guild_mystery_amulet(self):
        # 蓝票
        logger.hr('Guild mystery amulet', 2)
        self.screenshot()
        if not self.buy_check_money(self.O_GUILD_TOTAL, 240):
            return False
        number = self.check_remain(self.I_GUILD_BLUE)
        if number == 0:
            logger.warning('No mystery amulet can buy')
            return False
        self.buy_more(self.I_GUILD_BLUE, number)
        time.sleep(0.5)
        return True

    def _guild_black_daruma_scrap(self):
        # 黑碎
        logger.hr('Guild black daruma scrap', 2)
        self.screenshot()
        if not self.buy_check_money(self.O_GUILD_TOTAL, 200):
            return False
        number = self.check_remain(self.I_GUILD_SCRAP)
        if number == 0:
            logger.warning('No black daruma can buy')
            return False
        self.buy_one(self.I_GUILD_SCRAP, self.I_GUILD_CHECK_SCRAP)
        time.sleep(0.5)
        return True

    def _guild_skin_ticket(self, num: int = 0):
        # 皮肤券
        logger.hr('Guild skin ticket', 2)
        if num == 0:
            logger.warning('No buy skin ticket')
            return False
        self.screenshot()
        if not self.buy_check_money(self.O_GUILD_TOTAL, 50):
            return False
        # 检查功勋商店皮肤券 本周剩余数量
        number = self.check_remain(self.I_GUILD_SKIN)
        if number == 0:
            logger.warning('No skin ticket can buy')
            return False
        # 购买功勋商店皮肤券
        self.buy_more(self.I_GUILD_SKIN, number)
        time.sleep(0.5)
        return True

    def check_remain(self, image: RuleImage) -> int:
        self.O_GUILD_REMAIN.roi[0] = image.roi_front[0] - 38
        self.O_GUILD_REMAIN.roi[1] = image.roi_front[1] + 83
        logger.info(f'Image roi {image.roi_front}')
        logger.info(f'GUILD REMAIN roi {self.O_GUILD_REMAIN.roi}')
        self.screenshot()
        result = self.O_GUILD_REMAIN.ocr(self.device.image)
        logger.warning(result)
        result = result.replace('？', '2').replace('?', '2').replace(':', '；')
        try:
            result = re.findall(r'本周[剩刺][余条]数量(\d+)', result)[0]
            result = int(result)
        except:
            result = 0
        logger.info('Remain: %s' % result)
        return int(result)


if __name__ == '__main__':
    from module.config.config import Config
    from module.device.device import Device

    c = Config('日常1')
    d = Device(c)
    t = Guild(c, d)

    # t._guild_skin_ticket(5)
    t._guild_honor_gift()

