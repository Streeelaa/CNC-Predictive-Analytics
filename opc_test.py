import asyncio
from asyncua import Client

url = "opc.tcp://127.0.0.1:4840"

async def main():
    print(f"Попытка подключения к АксиОМА Контролл ({url}) ...")
    
    async with Client(url=url) as client:
        print("✅ Успешное подключение к OPC UA серверу!\n")
        
        try:
            # 1. Задаем прямые адреса тегов (скопировали из вашего сканера)
            node_speed = client.get_node("ns=1;s=127.0.0.1/Channel 1/Axis 5 (S1)/CurVel")
            node_torq = client.get_node("ns=1;s=127.0.0.1/Channel 1/Axis 5 (S1)/CurTorq")
            node_time = client.get_node("ns=1;s=127.0.0.1/Channel 1/Program work time")
            
            # 2. Читаем значения
            speed_val = await node_speed.read_value()
            torq_val = await node_torq.read_value()
            time_val = await node_time.read_value()
            
            # 3. Выводим на экран
            print("📡 ТЕКУЩИЕ ДАННЫЕ СО СТАНКА:")
            print(f"   ⚙️ Скорость шпинделя: {speed_val} об/мин")
            print(f"   💪 Крутящий момент:  {torq_val} Нм")
            print(f"   ⏱️ Время в работе:    {time_val} сек")
            
        except Exception as e:
            print(f"⚠️ Ошибка при чтении: {e}")

if __name__ == "__main__":
    asyncio.run(main())