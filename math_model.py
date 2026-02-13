import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp

MU_KERBIN = 3.53e12            # гравитационный параметр Кербина (м^3/с^2) 
R_KERBIN = 600_000             # радиус Кербина (м)
g0 = 9.81                      # стандартное ускорение свободного падения (м/с^2)
MASS_KERBIN = 5.29e22          # масса Кербина (кг)
rho0 = 1.225                   # плотность атмосферы на уровне моря (кг/м^3)
H = 5600                       # шкала высоты (м)
C_d = 0.5                      # коэффициент сопротивления (безмерная величина)
S = 0.25 * np.pi * (1.3)**2    # площадь поперечного сечения (м^2)
mass = 15_097                  # начальная масса ракеты (кг)

stage1 = {
    "dry": 2540,
    "fuel": 8000,
    "isp_sl": 250,
    "isp_vac": 320,
    "thrust_sl": 167_970,
    "thrust_vac": 215_000,
    "t": 117,
}

stage2 = {
    "dry": 1600,
    "fuel": 3000,
    "isp_sl": 85,
    "isp_vac": 345,
    "thrust_sl": 14_780,
    "thrust_vac": 60_000,
    "t": 169,
}

# угол тангажа
def calculate_pitch(h):
    if h <= 1000:
        return np.radians(90)
    elif h < 45000:
        progress = (h - 1000) / (45000 - 1000)
        angle_deg = 90 - (75 * progress)
        return np.radians(angle_deg)
    else:
        return np.radians(15)

# плотность атмосферы на высоте h
def p_h(h):
    if h >= 70_000:
        return 0.0
    return rho0 * np.exp(-h / H)

# сила сопротивления воздуха
def drag_force(v, h):
    return 0.5 * p_h(h) * C_d * S * v**2

# функция вычисляющая производные
def model(t, state):
    x, y, v_x, v_y, m = state

    r = np.sqrt(x**2 + y**2)
    h = r - R_KERBIN

    v = np.sqrt(v_x**2 + v_y**2) + 1e-10

    pitch = calculate_pitch(h)

    p = np.exp(-h / H) # атмосферное давление

    if t <= 117: # работа I ступени
        m_dot = stage1["fuel"] / stage1["t"]
        isp = stage1["isp_vac"] + (stage1["isp_sl"] - stage1["isp_vac"]) * p
    elif 118 < t <= 188: # работа II ступени
        m_dot = stage2["fuel"] / stage2["t"]
        isp = stage2["isp_vac"] + (stage2["isp_sl"] - stage2["isp_vac"]) * p
    else:
        m_dot = 0
        isp = 0

    # сила тяги
    thrust = m_dot * isp * g0
    thrust_x = thrust * np.cos(pitch)
    thrust_y = thrust * np.sin(pitch)

    # сила гравитации
    g_scale = MU_KERBIN / (r ** 3)
    grav_x = -g_scale * x
    grav_y = -g_scale * y

    # сила аэродинамического сопротивления
    F_drag = drag_force(v, h)
    drag_x = -F_drag * v_x / v
    drag_y = -F_drag * v_y / v

    a_x = (thrust_x + drag_x) / m + grav_x
    a_y = (thrust_y + drag_y) / m + grav_y
    
    dm_dt = -m_dot

    return [v_x, v_y, a_x, a_y, dm_dt]

initial_state = [0.0, R_KERBIN, 0.0, 0.0, mass]
sol = solve_ivp(model, [0, 117], initial_state, method="RK45", max_step=0.1)

initial_state2 = sol.y[:, -1]
initial_state2[4] -= stage1["dry"]
sol2 = solve_ivp(model, [117, 350], initial_state2, method="RK45", max_step=0.1)

t_mod = np.concatenate((sol.t, sol2.t))
x_mod = np.concatenate((sol.y[0], sol2.y[0]))
y_mod = np.concatenate((sol.y[1], sol2.y[1]))
v_x_mod = np.concatenate((sol.y[2], sol2.y[2]))
v_y_mod = np.concatenate((sol.y[3], sol2.y[3]))
m_mod = np.concatenate((sol.y[4], sol2.y[4]))

r_mod = np.sqrt(x_mod**2 + y_mod**2)
h_mod = r_mod - R_KERBIN
v_mod = np.sqrt(v_x_mod**2 + v_y_mod**2)

data_ksp = pd.read_csv("data_ksp.csv", sep=";")
ksp_time = data_ksp["time"][data_ksp.time <= 350]
ksp_altitude = data_ksp["altitude"][data_ksp.time <= 350]
ksp_speed = data_ksp["speed"][data_ksp.time <= 350]
ksp_mass = data_ksp["mass"][data_ksp.time <= 350]

plt.figure(figsize=(15, 4))

plt.subplot(1, 3, 1)
plt.plot(ksp_time, ksp_altitude/1000, "b-", label="KSP", linewidth=1.5, alpha=0.7)
plt.plot(t_mod, h_mod/1000, "r--", label="Модель", linewidth=2)
plt.xlabel("Время, с")
plt.ylabel("Высота, км")
plt.title("Высота")
plt.grid(True, alpha=0.3)
plt.legend()

plt.subplot(1, 3, 2)
plt.plot(ksp_time, ksp_speed, "b-", label="KSP", linewidth=1.5, alpha=0.7)
plt.plot(t_mod, v_mod, "r--", label="Модель", linewidth=2)
plt.xlabel("Время, с")
plt.ylabel("Скорость, м/с")
plt.title("Cкорость")
plt.grid(True, alpha=0.3)
plt.legend()

plt.subplot(1, 3, 3)
plt.plot(ksp_time, ksp_mass, "b-", label="KSP", linewidth=1.5, alpha=0.7)
plt.plot(t_mod, m_mod, "r--", label="Модель", linewidth=2)
plt.xlabel("Время, с")
plt.ylabel("Масса, кг")
plt.title("Масса")
plt.grid(True, alpha=0.3)
plt.legend()

plt.tight_layout()
plt.savefig("graphics.png")
plt.show()
