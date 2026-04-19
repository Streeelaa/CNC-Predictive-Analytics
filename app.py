import streamlit as st
from catboost import CatBoostClassifier
import pandas as pd
import numpy as np
import asyncio
from asyncua import Client
import time

# --- 1. АСИНХРОННАЯ ФУНКЦИЯ ДЛЯ СВЯЗИ СО СТАНКОМ ---
async def fetch_opc_data():
    url = "opc.tcp://127.0.0.1:4840"
    # Уменьшаем таймаут, чтобы интерфейс не зависал, если АксиОМА выключена
    async with Client(url=url, timeout=2.0) as client:
        node_speed = client.get_node("ns=1;s=127.0.0.1/Channel 1/Axis 5 (S1)/CurVel")
        node_torq = client.get_node("ns=1;s=127.0.0.1/Channel 1/Axis 5 (S1)/CurTorq")
        node_time = client.get_node("ns=1;s=127.0.0.1/Channel 1/Program work time")
        
        speed = await node_speed.read_value()
        torq = await node_torq.read_value()
        time_str = await node_time.read_value()
        
        return speed, torq, time_str

def parse_time_to_minutes(time_str):
    try:
        h, m, s = map(int, str(time_str).split(':'))
        return h * 60 + m + s / 60.0
    except:
        return 0.0

# --- 2. ЗАГРУЗКА МОДЕЛИ И ПАМЯТЬ ---
@st.cache_resource
def load_model():
    m = CatBoostClassifier()
    m.load_model('catboost_model.cbm')
    return m

model = load_model()

# Начальные значения по умолчанию (Штатная работа)
if 'speed' not in st.session_state: st.session_state.speed = 1500.0
if 'torq' not in st.session_state: st.session_state.torq = 40.0
if 'wear' not in st.session_state: st.session_state.wear = 10.0

# --- 3. ИНТЕРФЕЙС ПРИЛОЖЕНИЯ ---
st.title('🤖 Цифровой двойник станка (АксиОМА)')

# Тумблер автообновления
auto_update = st.toggle('🟢 Автоматический опрос станка (OPC UA)', value=False)

if auto_update:
    try:
        raw_speed, raw_torq, raw_time = asyncio.run(fetch_opc_data())
        st.session_state.speed = float(raw_speed)
        st.session_state.torq = float(raw_torq)
        st.session_state.wear = parse_time_to_minutes(raw_time)
        st.success('📡 Связь установлена. Идет поток данных...', icon="✅")
    except Exception as e:
        st.error(f'❌ Ошибка связи со станком. Проверьте АксиОМУ! ({e})')
        auto_update = False # Выключаем тумблер при ошибке

st.markdown('---')
st.subheader('📊 Телеметрия')
col1, col2 = st.columns(2)

with col1:
    type_display = st.selectbox('Качество детали', ['L (Низкое)', 'M (Среднее)', 'H (Высокое)'], index=2) # Поставил по умолчанию высокое H
    type_mapping = {'L (Низкое)': 0, 'M (Среднее)': 1, 'H (Высокое)': 2}
    type_val = type_mapping[type_display]

    # Данные (обновляются сами, если включен тумблер)
    rotational_speed = st.number_input('Скорость шпинделя (об/мин)', value=st.session_state.speed)
    torque = st.number_input('Крутящий момент (Нм)', value=st.session_state.torq)
    tool_wear = st.number_input('Износ инструмента (мин)', value=st.session_state.wear)

with col2:
    has_temp_sensors = st.checkbox('🌡️ Внешние датчики температуры', value=True)
    if has_temp_sensors:
        # ТЕПЕРЬ В ГРАДУСАХ ЦЕЛЬСИЯ!
        air_temp_c = st.slider('Температура воздуха [°C]', 10.0, 40.0, 25.0)
        process_temp_c = st.slider('Температура шпинделя [°C]', 20.0, 70.0, 35.0)
        
        # Переводим в Кельвины "под капотом" для нейросети
        air_temp_k = air_temp_c + 273.15
        process_temp_k = process_temp_c + 273.15
        temp_diff = process_temp_k - air_temp_k
    else:
        air_temp_k = np.nan
        process_temp_k = np.nan
        temp_diff = np.nan

# Считаем производные признаки
power = rotational_speed * torque
torque_wear_ratio = torque / (tool_wear + 1)

# Формируем пакет данных
input_data = pd.DataFrame({
    'Type': [type_val],
    'Air temperature [K]': [air_temp_k],
    'Process temperature [K]': [process_temp_k],
    'Rotational speed [rpm]': [rotational_speed],
    'Torque [Nm]': [torque],
    'Tool wear [min]': [tool_wear],
    'Power': [power],
    'Temp_diff': [temp_diff],
    'Torque_Wear_Ratio': [torque_wear_ratio]
})

st.markdown('---')
# АНАЛИЗАТОР
st.subheader('🧠 Вердикт нейросети')
prediction = model.predict(input_data)
probability = model.predict_proba(input_data)[0][1] 

# Красивый прогресс-бар вероятности
st.progress(probability)

if prediction[0] == 1:
    st.error(f'⚠️ ВЫСОКИЙ РИСК ПОЛОМКИ ИЛИ БРАКА! Вероятность: {probability:.1%}')
else:
    st.success(f'✅ Станок работает в штатном режиме. Вероятность поломки: {probability:.1%}')

# Магия автообновления страницы (перезапуск скрипта каждую секунду)
if auto_update:
    time.sleep(1) # Ждем 1 секунду
    st.rerun()    # Перерисовываем страницу заново