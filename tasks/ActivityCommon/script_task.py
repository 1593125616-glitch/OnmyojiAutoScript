# This file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey

from tasks.ActivityCommon.challenge import Challenge


class ScriptTask(Challenge):
    """ 活动爬塔 """

    def run(self):
        config = self.config.activity_common
        self.run_config(config)
