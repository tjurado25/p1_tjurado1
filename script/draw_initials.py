#!/usr/bin/env python3

import math
import rospy
from geometry_msgs.msg import Twist
from std_srvs.srv import Empty
from turtlesim.srv import TeleportAbsolute, SetPen


class TurtleDrawer:
    def __init__(self):
        self.pub = rospy.Publisher("/turtle1/cmd_vel", Twist, queue_size=10)

        rospy.wait_for_service("/clear")
        rospy.wait_for_service("/reset")
        rospy.wait_for_service("/turtle1/teleport_absolute")
        rospy.wait_for_service("/turtle1/set_pen")

        self.clear_srv = rospy.ServiceProxy("/clear", Empty)
        self.reset_srv = rospy.ServiceProxy("/reset", Empty)
        self.teleport_srv = rospy.ServiceProxy("/turtle1/teleport_absolute", TeleportAbsolute)
        self.pen_srv = rospy.ServiceProxy("/turtle1/set_pen", SetPen)

        rospy.sleep(0.2)

    # ---------------- BASIC HELPERS ----------------

    def pen(self, down=True, r=255, g=255, b=255, width=3):
        off = 0 if down else 1
        self.pen_srv(r, g, b, width, off)

    def stop(self):
        self.pub.publish(Twist())

    def move(self, distance, speed=1.0):
        msg = Twist()
        msg.linear.x = speed if distance >= 0 else -speed
        duration = abs(distance / speed)

        start = rospy.Time.now()
        rate = rospy.Rate(60)

        while (rospy.Time.now() - start).to_sec() < duration and not rospy.is_shutdown():
            self.pub.publish(msg)
            rate.sleep()

        self.stop()

    def arc(self, radius, angle_rad, speed=1.0):
        msg = Twist()

        v = abs(speed)
        w = v / abs(radius)

        msg.linear.x = v
        msg.angular.z = w if angle_rad >= 0 else -w

        duration = abs(angle_rad / w)

        start = rospy.Time.now()
        rate = rospy.Rate(60)

        while (rospy.Time.now() - start).to_sec() < duration and not rospy.is_shutdown():
            self.pub.publish(msg)
            rate.sleep()

        self.stop()

    def teleport(self, x, y, theta=0.0):
        self.teleport_srv(x, y, theta)

    # ---------------- LETTERS ----------------

    def draw_T(self, x, y, top=1.8, stem=2.2):
        """
        Draw clean centered T
        """

        # Top bar (centered)
        self.pen(False)
        self.teleport(x - top / 2.0, y, 0.0)
        self.pen(True)
        self.move(top)

        # Stem downward from center
        self.pen(False)
        self.teleport(x, y, -math.pi / 2.0)
        self.pen(True)
        self.move(stem)

    def draw_J(self, x, y, top=1.6, down=2.4, radius=0.55, bottom=0.9):
        """
        Draw clean J with centered top cap
        """

        # Top bar
        self.pen(False)
        self.teleport(x - top / 2.0, y, 0.0)
        self.pen(True)
        self.move(top)

        # Vertical stroke from center of top
        self.pen(False)
        self.teleport(x, y, -math.pi / 2.0)
        self.pen(True)
        self.move(down)

        # Bottom hook
        self.arc(radius, -math.pi / 2.0, speed=0.9)
        self.move(bottom)


def main():
    rospy.init_node("draw_initials_node", anonymous=True)

    d = TurtleDrawer()

    d.reset_srv()
    rospy.sleep(0.2)
    d.clear_srv()
    rospy.sleep(0.2)

    # Draw initials
    d.draw_T(x=3.0, y=9.0)
    d.draw_J(x=6.5, y=9.0)

    d.stop()
    rospy.loginfo("Finished drawing initials.")


if __name__ == "__main__":
    main()
