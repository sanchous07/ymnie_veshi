import time
import numpy as np
import jetFunctions as j

count = 75
stepsBetween = 28
samples = 10
filename = "80 mm.txt"

try:
    j.initSpiAdc()
    j.initStepMotorGpio()

    j.stepBackward(count//2*stepsBetween)

    rows = []
    for i in range (count):
        values = []
        for k in range(samples):
            values.append(j.getAdc())
            time.sleep(0.05)
        rows.append((i*stepsBetween, np.median(values)))
    
        j.stepForward(stepsBetween)
        time.sleep(0.2)

    j.stepBackward(count//2 * stepsBetween)

    np.savetxt(filename, np.array(rows), fmt=["%d", "%.1f"], header="step adc")

finally:
    j.deinitSpiAdc()
    j.deinitStepMotorGpio()