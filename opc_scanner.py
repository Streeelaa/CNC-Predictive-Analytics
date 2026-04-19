import asyncio
from asyncua import Client

url = "opc.tcp://127.0.0.1:4840"

async def browse_recursive(node, depth=0, max_depth=4):
    """Рекурсивно обходит дерево и печатает его структуру"""
    if depth > max_depth:
        return
    try:
        children = await node.get_children()
        for child in children:
            browse_name = await child.read_browse_name()
            node_id = child.nodeid
            
            # Отступы для красивого вывода дерева
            indent = "    " * depth
            print(f"{indent}├── Имя: '{browse_name.Name}' | ID: {node_id}")
            
            # Мы ныряем только в нужные нам папки, чтобы не сканировать лишние системные файлы
            if browse_name.Name in ["127.0.0.1", "Channel 1", "Axis 5 (S1)"]:
                await browse_recursive(child, depth + 1, max_depth)
    except Exception:
        pass

async def main():
    print(f"Подключение к {url} для сканирования...")
    async with Client(url=url) as client:
        print("✅ Подключено! Сканируем структуру данных...\n")
        objects = client.nodes.objects
        await browse_recursive(objects, depth=0, max_depth=5)
        print("\n🏁 Сканирование завершено!")

if __name__ == "__main__":
    asyncio.run(main())