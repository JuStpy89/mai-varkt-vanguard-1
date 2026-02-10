import krpc
import time
import csv

TARGET_ALTITUDE = 150_000 # целевой апоцентр
TURN_START_ALTITUDE = 1000 # высота начала гравитационного поворота
TURN_END_ALTITUDE = 45_000 # высота конца гравитационного поворота
LAUNCH_AZIMUTH = 90 # азимут запуска

conn = krpc.connect(name="Vanguard-1") # подключение к игре через krpc
vessel = conn.space_center.active_vessel # активный корабль
ap = vessel.auto_pilot # автопилот

# потоки данных телеметрии
ut = conn.add_stream(getattr, conn.space_center, "ut") # время
altitude = conn.add_stream(getattr, vessel.flight(), "mean_altitude") # высота над уровнем моря
apoapsis = conn.add_stream(getattr, vessel.orbit, "apoapsis_altitude") # апоцентр
periapsis = conn.add_stream(getattr, vessel.orbit, "periapsis_altitude") # перицентр
speed = conn.add_stream(getattr, vessel.flight(vessel.orbit.body.reference_frame), "speed") # скорость
mass = conn.add_stream(getattr, vessel, "mass")

# создаем csv файл в который будем записывать данные о полете
with open("data_ksp.csv", "w", newline="") as csvfile:
    w = csv.writer(csvfile, delimiter=";")
    w.writerow(["time", "altitude", "speed", "mass"])

# функция для записи данных полета
def log_data():
    with open("data_ksp.csv", "a", newline="") as csvfile:
        w = csv.writer(csvfile, delimiter=";")
        w.writerow([
            round(time.time() - start_time, 2),
            round(altitude(), 2),
            round(speed(), 2),
            round(mass(), 2),
        ])

vessel.control.sas = False
vessel.control.rcs = False
vessel.control.throttle = 1.0 # устонавливаем тягу 100%

print("3...")
time.sleep(1)
print("2...")
time.sleep(1)
print("1...")
time.sleep(1)
print("Launch!")

start_time = time.time()

ap.engage() # включаем автопилот
ap.target_pitch_and_heading(90, LAUNCH_AZIMUTH) # смотрим строго наверх
print("Launching I stage!")
vessel.control.activate_next_stage() # активируем I ступень

while apoapsis() < TARGET_ALTITUDE:
    log_data()
    if TURN_START_ALTITUDE < altitude() < TURN_END_ALTITUDE:
        frac = (altitude() - TURN_START_ALTITUDE) / (TURN_END_ALTITUDE - TURN_START_ALTITUDE) # прогресс поворота от 0 до 1
        new_pitch = 90 - (75 * frac) # постепенно наклоняем ракету до 15 градусов
        vessel.auto_pilot.target_pitch_and_heading(new_pitch, LAUNCH_AZIMUTH)
    # отделение I ступени после окончания топлива и запуск II
    if vessel.thrust == 0:
        time.sleep(0.5)
        print("I stage separation...")
        vessel.control.activate_next_stage() # отделение I ступени
        time.sleep(0.5)
        print("Launching II stage!")
        vessel.control.activate_next_stage() # запуск II ступени
    time.sleep(0.1)

vessel.control.throttle = 0.0 # устонавлиаем тягу 0%
print(f"Target apoapsis {int(apoapsis())} reached!") # целевой апоцентр достигунт

vessel.auto_pilot.target_pitch_and_heading(0, LAUNCH_AZIMUTH) # направляем нос ракеты строго по горизонту
print("Reaching the apoapsis......")

# выход в точку апоцентра
while vessel.orbit.time_to_apoapsis > 5:
    log_data()
    time.sleep(0.1)

# стабилизация вращением
print("Spin-up before launching III stage...")
vessel.auto_pilot.disengage() # отключаем автопилот
vessel.control.roll = 1.0 # начинаем раскручивать ракету
time.sleep(3) # ждем 3 секунды
vessel.control.roll = 0.0 # перестаем раскручивать ракету

vessel.control.activate_next_stage() # раскрытие обтекателя спутника
time.sleep(1)
print("II stage separation...")
vessel.control.activate_next_stage() # отделение II ступени
time.sleep(1)
print("Launching III stage!")
vessel.control.activate_next_stage() # запуск III ступени

# ждем выгорания III ступени
while vessel.thrust > 0:
    log_data()
    time.sleep(0.1)

# отделение III ступени
print("III stage separation...")
vessel.control.activate_next_stage()

print("Activating solar panels...")
vessel.control.solar_panels = True # активируем солнечные панели
print("Activating antennas...")
vessel.control.antennas = True # активируем антенны связи

print("The satellite was successfully launched into orbit!")
print(f"Apoapsis: {int(apoapsis()) // 1000} km.")
print(f"Periapsis: {int(periapsis()) // 1000} km.")
