import numpy as np
import matplotlib.pyplot as plt
import os

dataPath = "C:/Users/sashe/ymnie_veshi/Лабораторная по струе (расход)/стартовый набор/Пример данных"
pressureCalibration = [
    ("calibration/00 Pa.txt", 0),
    ("calibration/45 Pa.txt", 45),   
]

# Калибровка давления:
# k = 0.045191 Па/отсчёт
# b = -9405.933 Па

# Калибровка перемещения:
# 1 шаг = 3.600e-05 м
# Сечение  0 мм: расход = 6.401 г/с
# Сечение 10 мм: расход = 6.900 г/с
# Сечение 20 мм: расход = 7.277 г/с
# Сечение 30 мм: расход = 9.377 г/с
# Сечение 40 мм: расход = 9.983 г/с
# Сечение 50 мм: расход = 8.887 г/с
# Сечение 60 мм: расход = 11.435 г/с
# Сечение 70 мм: расход = 11.403 г/с

calibrationSteps = 500  # калибровка перемещения: сколько шагов и перемещение
calibrationDistanceMm = 18                                             # равное 18 мм (из примера)
distances = [0, 10, 20, 30, 40, 50, 60, 70]  # расстояния сечений от сопла, мм
rho = 1.2  # плотность воздуха, кг/м^3
edgeCount = 5  # количество точек на каждом краю профиля для определения нуля

def load_profile(filename): #читаем файлы
    data = np.loadtxt(filename)

    steps = data[:, 0]
    adc = data[:, 1]

    valid = np.isfinite(steps) & np.isfinite(adc) & (adc < 500000)
    steps = steps[valid]                                           # удаляю сбойные отсчёты АЦП
    adc = adc[valid]

    return steps, adc

# ===============================калибровка==============================================

def calculate_pressure_calibration(): # находим коэффициенты

    adc_means = []
    pressures = []

    for filename, pressure in pressureCalibration:
        path = os.path.join(dataPath, filename)
        steps, adc = load_profile(path)

        adc_means.append(np.mean(adc))
        pressures.append(pressure)

    adc_means = np.asarray(adc_means)
    pressures = np.asarray(pressures)

    k, b = np.polyfit(adc_means, pressures, 1)

    print("Калибровка давления:")
    print("k = {:.6f} Па/отсчёт".format(k))
    print("b = {:.3f} Па".format(b))

    fit_x = np.linspace(np.min(adc_means), np.max(adc_means), 100)  # график калибровки давления

    plt.figure()
    fit_x = np.linspace(min(adc_means), max(adc), 100)
    plt.plot(adc_means, pressures, "*", label="Измерения")
    plt.plot(fit_x, np.polyval([k, b], fit_x), label="P = %.3f·N %+.1f [мм рт. ст.]" % (k, b))
    plt.xlabel("Отсчёты АЦП")
    plt.ylabel("Давление [мм рт. ст.]")
    plt.grid(which="major")
    plt.grid(which="minor", linestyle="--")
    plt.minorticks_on()
    plt.legend()
    plt.savefig("pressure-calibration.png", dpi=200)
    plt.close()

    return k, b

def calculate_distance_calibration(): # находим длину одного шага

    steps = np.array([0, calibrationSteps], dtype=float)
    distance = np.array([0, calibrationDistanceMm / 1000], dtype=float)

    stepLength = calibrationDistanceMm / 1000 / calibrationSteps

    fit_steps = np.linspace(0, calibrationSteps, 100)

    print("\nКалибровка перемещения:")
    print("1 шаг = {:.3e} м".format(stepLength))

    plt.figure()
    plt.plot(steps, distance * 1000, "*", label="Измерения")
    plt.plot(fit_steps, fit_steps * stepLength * 1000, label="x = {:.5f}·N [мм]".format(stepLength * 1000))
    plt.xlabel("Число шагов двигателя")
    plt.ylabel("Перемещение, мм")
    plt.grid(True)
    plt.minorticks_on()
    plt.grid(which="minor", linestyle="--")
    plt.legend()
    plt.tight_layout()
    plt.savefig("distance-calibration.png", dpi=200)
    plt.close()

    return stepLength

# ==== обработка профилей скорости ===========================================================

def calculate_velocity(filename, k, stepLength): #находим скорость (возвращает координату х в м и скорость в м/с)
    steps, adc = load_profile(filename)

    
    n = edgeCount          # определяем ноль давления по краям профиля
    left = np.median(adc[:n])
    right = np.median(adc[-n:])

    zero = np.interp(
        np.arange(len(adc)),
        [n / 2, len(adc) - n / 2],
        [left, right]
    )

    pressure = k * (adc - zero) # давление относительно нулевой линии данного профиля

    left_noise = adc[:n] - left # оценка шума по краям профиля
    right_noise = adc[-n:] - right
    edge_noise = np.concatenate((left_noise, right_noise))

    pressure_threshold = max(3 * abs(k) * np.std(edge_noise), 3)
    
    pressure[pressure < pressure_threshold] = 0  # пренебрегаем отрицительным и малым давлением

    
    velocity = np.sqrt(2 * pressure / rho) # уравнение бернулли

    x = steps * stepLength # шаги в метры

    if np.sum(velocity) > 0:   #центрирование (методом центра масс)
        xCenter = np.sum(x * velocity) / np.sum(velocity)
    else:
        xCenter = 0

    x = x - xCenter

    return x, velocity

# ======= расчет расхода ======================================================================

def calculate_outgo(x, velocity): 
    radius = np.abs(x)

    f = rho * 2 * np.pi * radius * velocity
    outgo = np.trapezoid(f, x) / 2

    return abs(outgo) #кг/с

# ===== сама программа ======================================================================

def main():
    k, b = calculate_pressure_calibration()
    stepLength = calculate_distance_calibration()

    outgoValues = []
    velocityData = []

    for d in distances:
        filename = os.path.join(dataPath, "{:02d} mm.txt".format(d))

        x, velocity = calculate_velocity(filename, k, stepLength)
        outgo = calculate_outgo(x, velocity)

        outgoValues.append(outgo)
        velocityData.append((x, velocity))

        print("Сечение {:2d} мм: расход = {:.3f} г/с".format(
            d, outgo * 1000
        ))

    plt.figure() # график профилей скорости

    for d, (x, velocity), outgo in zip(
        distances, velocityData, outgoValues
    ):
        plt.plot(x * 1000, velocity, label="Q ({:02d} мм) = {:.2f} г/с".format(d, outgo * 1000))

    plt.xlabel("Расстояние от оси струи, мм")
    plt.ylabel("Скорость, м/с")
    plt.grid(True)
    plt.minorticks_on()
    plt.grid(which="minor", linestyle="--")
    plt.legend()
    plt.tight_layout()
    plt.savefig("velocity-outgo.png", dpi=200)
    plt.close()

    distancesArray = np.asarray(distances, dtype=float) # график расхода от расстояния
    outgoArray = np.asarray(outgoValues) * 1000  # г/с

    plt.figure()
    plt.plot(distancesArray, outgoArray, "*", label="Измерения")

    if len(distancesArray) >= 2:
        fit = np.polyfit(distancesArray, outgoArray, 1)
        fit_x = np.linspace(np.min(distancesArray), np.max(distancesArray),100)
        fit_y = np.polyval(fit, fit_x)

        plt.plot(fit_x, fit_y, label="Q = {:.4f}·x {:+.3f} [г/с]".format(fit[0], fit[1]))

    plt.xlabel("Расстояние от сопла, мм")
    plt.ylabel("Массовый расход, г/с")
    plt.grid(True)
    plt.minorticks_on()
    plt.grid(which="minor", linestyle="--")
    plt.legend()
    plt.tight_layout()
    plt.savefig("outgo-distance.png", dpi=200)
    plt.close()

    print("\nОбработка завершена.")

if __name__ == "__main__":
    main()