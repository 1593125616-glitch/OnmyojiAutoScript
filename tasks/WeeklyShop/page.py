# 每周商店页面：功勋商店沿用大富翁任务已有的页面定义，这里只新增寮内采办页
from tasks.GameUi.default_pages import page_shirin
from tasks.GameUi.page_definition import Page
from tasks.WeeklyShop.assets import WeeklyShopAssets
from tasks.RichMan.page import page_guild_store  # noqa: F401  复用同一页面对象

page_guild_procurement = Page(WeeklyShopAssets.I_GUILD_STORE_PROCUREMENT_PAGE, priority=75, category='guild')
page_guild_procurement.connect(page_shirin, WeeklyShopAssets.I_GUILD_CLOSE_RED, key="page_guild_procurement->page_shirin")
page_shirin.connect(page_guild_procurement, WeeklyShopAssets.I_GUILD_STORE_PROCUREMENT, key="page_shirin->page_guild_procurement")
