import cv2
import mediapipe as md
import numpy as np




def pushup_count(video_file, draw=True):
    md_drawing=md.solutions.drawing_utils
    md_drawing_styles=md.solutions.drawing_styles
    md_pose=md.solutions.pose

    count = 0
    position=None
    cap=cv2.VideoCapture(video_file)

    # with md_pose.Pose(
    #     min_detection_confidence=0.7,
    #     min_tracking_confidence=0.7) as pose:
    #     while True:
    #         ret, frame = cap.read()
    #         if not ret:
    #             break

    #         frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    #         result = pose.process(frame)
    #         imlist = []
    #         if result.pose_landmarks:
    #             md_drawing.draw_landmarks(
    #                 frame,result.pose_landmarks,md_pose.POSE_CONNECTIONS)
    #             for id, im in enumerate(result.pose_landmarks.landmark):
                    
    #                  #finding height, width of the image printed
    #                 h, w, _ = frame.shape
    #                 #Determining the pixels of the landmarks
    #                 cx, cy = int(im.x * w), int(im.y * h)
    #                 imlist.append([id, cx, cy])
    #                 if len(imlist) > 14 and len(imlist) != 0:
    #                     x1, y1 = imlist[12][1:]
    #                     x2, y2 = imlist[11][1:]
    #                     x3, y3 = imlist[14][1:]
                        
    #                     cv2.line(frame, (x1, y1), (x2, y2), (255,255,255), 3)
    #                     cv2.line(frame, (x3, y3), (x2, y2), (255,255,255), 3)                        
    #                     cv2.circle(frame, (x1, y1), 5, (0,0,255), cv2.FILLED)
    #                     cv2.circle(frame, (x1, y1), 15, (0,0,255), 2)
    #                     cv2.circle(frame, (x2, y2), 5, (0,0,255), cv2.FILLED)
    #                     cv2.circle(frame, (x2, y2), 15, (0,0,255), 2)
    #                     cv2.circle(frame, (x3, y3), 5, (0,0,255), cv2.FILLED)
    #                     cv2.circle(frame, (x3, y3), 15, (0,0,255), 2)
                    
                        
            
    #         if len(imlist) > 14 and len(imlist) != 0:
    #             if ((imlist[12][2] - imlist[14][2])>=15 and (imlist[11][2] - imlist[13][2])>=15):
    #                  position = "down"
    #                  print(position)
    #             if ((imlist[12][2] - imlist[14][2])<=5 and (imlist[11][2] - imlist[13][2])<=5) and position == "down":
    #                 position = "up"
    #                 count +=1                     
    #                 print(position, count)        

            
    #         # Display the pushup count on the top right corner
    #         # cv2.putText(frame, f"Pushup Count: {count}", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

    #         # cv2.imshow("push-up counter", frame)
    #         # key=cv2.waitKey(1)
            
            
    #     cap.release()
    #     cv2.destroyAllWindows()
