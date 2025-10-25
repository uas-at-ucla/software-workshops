import numpy as np
import math
import time

'''class PID:
    def __init__(self, kp, ki, kd, target):
        """
        Initialize a variable-dimension PID controller.

        Args:
            kp (float or list): Proportional gain(s) per axis (or scalar).
            ki (float or list): Integral gain(s) per axis (or scalar).
            kd (float or list): Derivative gain(s) per axis (or scalar).
            target (tuple or array): Target position of any dimension.
        """
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.target = target
        self.integral = np.zeros_like(self.target)
        self.prev_error = np.zeros_like(self.target)
        self.current_pos = np.zeros_like(self.target)


    def reset(self, target=None):
        """
        Reset the internal state of the PID controller.

        Args:
            target (optional): New target to reset to.
        """
        self.target = target
        self.integral = np.zeros_like(self.target)
        self.prev_error = np.zeros_like(self.target)

    def get_error(self):
        """
        Returns:
            float: Magnitude of the last error vector.
        """
        return self.target - self.current_pos


    def update(self, current_pos, dt):
        """
        Compute the PID control signal.

        Args:
            current_pos (array-like): Current position (any dimension).
            dt (float): Time delta in seconds.

        Returns:
            np.ndarray: Control output vector.
        """
        self.current_pos = current_pos
        error = self.get_error()
        self.integral += error * dt
        derivative = (error - self.prev_error) / dt
        self.prev_error = error
        amt = self.kp * error + self.ki * self.integral + self.kd * derivative
        return amt'''
class PID:
    def __init__(self, kp, ki, kd, target):
        self.kp = np.asarray(kp, dtype=float)
        self.ki = np.asarray(ki, dtype=float)
        self.kd = np.asarray(kd, dtype=float)
        self.target = np.asarray(target, dtype=float)

        self.integral = np.zeros_like(self.target)
        self.prev_error = np.zeros_like(self.target)
        self._first = True
        self.vmax = None  # set to a float (m/s) if you want output clamp

    def reset(self, target=None, initial_measurement=None):
        if target is not None:
            self.target = np.asarray(target, dtype=float)
        self.integral[:] = 0.0
        if initial_measurement is not None:
            # Initialize prev_error to current error to avoid derivative kick
            m = np.asarray(initial_measurement, dtype=float)
            self.prev_error = self.target - m
            self._first = False
        else:
            self.prev_error[:] = 0.0
            self._first = True

    def update(self, measurement, dt):
        # Use a minimum dt to avoid huge derivative from tiny dt
        dt = float(dt)
        if dt < 1e-3:  # 1 ms minimum
            dt = 1e-3

        m = np.asarray(measurement, dtype=float)
        error = self.target - m

        # PI
        self.integral += error * dt

        # D with first-sample guard
        if self._first:
            derivative = np.zeros_like(error)
            self._first = False
        else:
            derivative = (error - self.prev_error) / dt

        self.prev_error = error

        out = self.kp * error + self.ki * self.integral + self.kd * derivative

        if self.vmax is not None:
            out = np.clip(out, -self.vmax, self.vmax)

        return out