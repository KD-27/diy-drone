"""Finds the printed AprilTag in the camera picture and works out where it hangs in the room."""
import cv2
import numpy as np

from mapping import turn

SIZE, NUMBER = .16, 7
CAMERA = np.array([.051, 0, 0])
WIDTH, HEIGHT, VIEW = 640, 480, 41.        # picture size and up-down view in degrees
F = HEIGHT / 2 / np.tan(np.radians(VIEW / 2))
K = np.array([[F, 0, WIDTH / 2], [0, F, HEIGHT / 2], [0, 0, 1.]])
AXES = np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0.]])        # camera (right, down, forward) to drone (forward, left, up)
CORNERS = np.array([[-1, 1, 0], [1, 1, 0], [1, -1, 0], [-1, -1, 0]], np.float32) * SIZE / 2


class Finder:
    def __init__(self):
        p = cv2.aruco.DetectorParameters()
        p.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
        self.d = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11), p)

    def look(self, grey, pose):
        """pose: x, y, z, roll, pitch, yaw in the map. Returns the marker's place in the map, or None."""
        corners, ids, _ = self.d.detectMarkers(np.ascontiguousarray(grey))
        if ids is None:
            return None
        for c, i in zip(corners, ids.ravel()):
            if i == NUMBER:
                ok, _, t = cv2.solvePnP(CORNERS, c.reshape(4, 2), K, None, flags=cv2.SOLVEPNP_IPPE_SQUARE)
                if ok and t[2, 0] < 5:
                    return turn(*pose[3:]) @ (AXES @ t[:, 0] + CAMERA) + pose[:3]
        return None
