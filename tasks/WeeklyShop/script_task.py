# This Python file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey
from time import sleep
from datetime import time, datetime, timedelta

from module.logger import logger
from module.exception import TaskEnd


from tasks.WeeklyShop.assets import WeeklyShopAssets
from tasks.WeeklyShop.config import WeeklyShop
from tasks.WeeklyShop.mall.mall import Mall
from tasks.WeeklyShop.guild import Guild
from tasks.WeeklyShop.shrine import Shrine
from tasks.WeeklyShop.thousand_things import ThousandThings


class ScriptTask(Mall, Guild, ThousandThings, Shrine):

    def run(self):
        con: WeeklyShop = self.config.weekly_shop
        # 千物宝箱
        self.execute_tt(con.thousand_things)
        # 神龛
        self.execute_shrine(con.shrine)
        # 功勋商店
        self.execute_guild(con.guild_store)
        # 寮内采办
        self.execute_guild_procurement(con.guild_procurement)
        # 商店
        self.execute_mall()

        self.set_next_run(task='WeeklyShop', success=True, finish=False)
        raise TaskEnd('WeeklyShop')


if __name__ == '__main__':
    from module.config.config import Config
    from module.device.device import Device
    c = Config('oas1')
    d = Device(c)
    t = ScriptTask(c, d)

    t.run()
    # t.execute_mall()



