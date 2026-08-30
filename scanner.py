import asyncio
from datetime import datetime
from aportalsmp import search, giftsFloors, update_auth
from config import *

class PortalsScanner:
    def init(self):
        self.auth = None
        self.floors = {}

    async def init_auth(self):
        self.auth = await update_auth(api_id=API_ID, api_hash=API_HASH)
        print("✅ Авторизация успешна")
        await self.update_floors()

    async def update_floors(self):
        self.floors = await giftsFloors(authData=self.auth)
        print(f"📊 Загружено floor цен: {len(self.floors)}")

    async def scan_listings(self):
        try:
            listings = await search(sort="latest", limit=50, authData=self.auth)
            
            opportunities = []
            for gift in listings:
                price = float(gift.price)
                name = gift.name
                floor = self.floors.get(name, 0)
                
                if floor <= 0:
                    continue
                
                commission = 1.05
                expected_profit = ((floor * 0.95) - (price * commission)) / (price * commission) * 100
                
                if expected_profit >= MIN_PROFIT_PERCENT and price <= MAX_PRICE_TON:
                    opportunities.append({
                        "name": name,
                        "price": price,
                        "floor": floor,
                        "profit": expected_profit,
                        "model": gift.model,
                        "backdrop": gift.backdrop,
                        "symbol": gift.symbol,
                        "id": gift.id
                    })
            
            return opportunities
            
        except Exception as e:
            print(f"⚠️ Ошибка сканирования: {e}")
            return []

    async def continuous_scan(self):
        await self.init_auth()
        
        print(f"🚀 Сканер запущен! Интервал: {SCAN_INTERVAL}с")
        print(f"💰 Минимальная прибыль: {MIN_PROFIT_PERCENT}%")
        
        while True:
            try:
                if datetime.now().minute % 5 == 0:
                    await self.update_floors()
                
                opportunities = await self.scan_listings()
                
                if opportunities:
                    for opp in sorted(opportunities, key=lambda x: x["profit"], reverse=True):
                        await self.send_alert(opp)
                else:
                    print(f"{datetime.now().strftime('%H:%M:%S')} ⏳ Нет выгодных сделок...")
                
                await asyncio.sleep(SCAN_INTERVAL)
                
            except Exception as e:
                print(f"⚠️ Ошибка: {e}")
                await asyncio.sleep(30)

    async def send_alert(self, opp):
        message = f"""🔥 НАЙДЕНА СДЕЛКА!

📦 {opp['name']}
💰 Цена: {opp['price']} TON
📊 Рынок: {opp['floor']} TON
📈 Профит: {opp['profit']:.1f}%

🔍 Детали:
• Модель: {opp['model']}
• Фон: {opp['backdrop']}
• Символ: {opp['symbol']}

🛒 Купить: https://t.me/portals?startapp={opp['id']}
"""
        try:
            from telegram import Bot
            bot = Bot(token=TELEGRAM_BOT_TOKEN)
            await bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=message, parse_mode="Markdown")
            print(f"📨 Отправлен алерт: {opp['name']} за {opp['price']} TON")
        except Exception as e:
            print(f"⚠️ Ошибка отправки: {e}")
