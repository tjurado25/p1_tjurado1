#!/usr/bin/env python3

import rospy
from geometry_msgs.msg import Twist

def main():
    rospy.init_node("move_turtle", anonymous=True)

    pub = rospy.Publisher("/turtle1/cmd_vel", Twist, queue_size=10)

    rate = rospy.Rate(10)  # 10 Hz publishing rate

    msg = Twist()
    msg.linear.x = 1.0      # move forward
    msg.angular.z = 1.0     # rotate (makes it curve)

    start_time = rospy.Time.now()

    # Move for 3 seconds
    while not rospy.is_shutdown():
        current_time = rospy.Time.now()
        if (current_time - start_time).to_sec() > 3.0:
            break

        pub.publish(msg)
        rate.sleep()

    # Stop the turtle
    msg.linear.x = 0.0
    msg.angular.z = 0.0
    pub.publish(msg)

if __name__ == "__main__":
    main()
