#!/usr/bin/env python3
import math
import random
import rospy

from geometry_msgs.msg import Twist
from turtlesim.msg import Pose
from turtlesim.srv import Spawn, Kill


class HunterRunner:
    def __init__(self):
        rospy.init_node("hunter_runner", anonymous=False)

        # Names
        self.hunter_name = "turtle1"
        self.runner_name = "runner"

        # State
        self.hunter_pose = None
        self.runner_pose = None

        # Runner motion
        self.runner_lin_x = 1.0
        self.runner_ang_z = 0.0
        self.last_ang_change = rospy.Time.now()
        self.ang_change_period = rospy.Duration(2.0)

        # Hunter motion
        self.hunter_max_lin = 1.0
        self.hunter_max_ang = 2.0

        # Catch threshold
        self.catch_dist = 1.0

        # Publishers
        self.hunter_pub = rospy.Publisher(f"/{self.hunter_name}/cmd_vel", Twist, queue_size=10)
        self.runner_pub = rospy.Publisher(f"/{self.runner_name}/cmd_vel", Twist, queue_size=10)

        # Subscribers
        rospy.Subscriber(f"/{self.hunter_name}/pose", Pose, self._hunter_pose_cb)
        rospy.Subscriber(f"/{self.runner_name}/pose", Pose, self._runner_pose_cb)

        # Services
        rospy.wait_for_service("/spawn")
        rospy.wait_for_service("/kill")
        self.spawn_srv = rospy.ServiceProxy("/spawn", Spawn)
        self.kill_srv = rospy.ServiceProxy("/kill", Kill)

        # Spawn first runner
        self.spawn_runner()

    def _hunter_pose_cb(self, msg: Pose):
        self.hunter_pose = msg

    def _runner_pose_cb(self, msg: Pose):
        self.runner_pose = msg

    def kill_runner_if_exists(self):
        try:
            self.kill_srv(self.runner_name)
        except rospy.ServiceException:

            pass

    def spawn_runner(self):
        # Kill old runner if it exists
        self.kill_runner_if_exists()


        self.runner_pose = None


        x, y, theta = self._random_spawn_far_from_hunter(min_dist=2.0)

        # Spawn runner
        resp = self.spawn_srv(x, y, theta, self.runner_name)
        rospy.loginfo(f"Spawned runner: {resp.name} at ({x:.2f}, {y:.2f})")


        self.runner_ang_z = random.uniform(-1.0, 1.0)
        self.last_ang_change = rospy.Time.now()


        try:
            self.runner_pose = rospy.wait_for_message(f"/{self.runner_name}/pose", Pose, timeout=1.0)
        except rospy.ROSException:
            rospy.logwarn("Runner pose not received yet after spawn (will be updated by subscriber).")

    def _random_spawn_far_from_hunter(self, min_dist: float):
        for _ in range(50):
            x = random.uniform(1.0, 10.0)
            y = random.uniform(1.0, 10.0)
            theta = random.uniform(-math.pi, math.pi)


            if self.hunter_pose is None:
                return x, y, theta

            d = math.hypot(x - self.hunter_pose.x, y - self.hunter_pose.y)
            if d >= min_dist:
                return x, y, theta


        return random.uniform(1.0, 10.0), random.uniform(1.0, 10.0), random.uniform(-math.pi, math.pi)

    def publish_runner_cmd(self):
        now = rospy.Time.now()
        if now - self.last_ang_change >= self.ang_change_period:
            self.runner_ang_z = random.uniform(-1.0, 1.0)
            self.last_ang_change = now

        cmd = Twist()
        cmd.linear.x = self.runner_lin_x
        cmd.angular.z = self.runner_ang_z
        self.runner_pub.publish(cmd)

    def publish_hunter_cmd(self):
        if self.hunter_pose is None or self.runner_pose is None:
            return

        dx = self.runner_pose.x - self.hunter_pose.x
        dy = self.runner_pose.y - self.hunter_pose.y
        dist = math.hypot(dx, dy)

        if dist < self.catch_dist:
            rospy.loginfo(f"Hunter caught runner (<{self.catch_dist:.2f}). Respawning runner.")
            self._stop_hunter_once()
            self.spawn_runner()
            rospy.sleep(0.1)
            return


        target_heading = math.atan2(dy, dx)
        heading_error = self._angle_wrap(target_heading - self.hunter_pose.theta)

        cmd = Twist()
        cmd.angular.z = max(-self.hunter_max_ang, min(self.hunter_max_ang, 4.0 * heading_error))

        align = max(0.0, math.cos(heading_error))
        cmd.linear.x = min(self.hunter_max_lin, 1.0 * align)

        self.hunter_pub.publish(cmd)

    def _stop_hunter_once(self):
        cmd = Twist()
        cmd.linear.x = 0.0
        cmd.angular.z = 0.0
        self.hunter_pub.publish(cmd)

    @staticmethod
    def _angle_wrap(a: float) -> float:
        while a > math.pi:
            a -= 2.0 * math.pi
        while a < -math.pi:
            a += 2.0 * math.pi
        return a

    def run(self):
        rate = rospy.Rate(20)
        while not rospy.is_shutdown():
            self.publish_runner_cmd()
            self.publish_hunter_cmd()
            rate.sleep()


if __name__ == "__main__":
    HunterRunner().run()
