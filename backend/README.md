# Victory Reels Backend

A Django REST API backend for Victory Reels. This backend handles user onboarding, profile management, and other functionality for the Victory Reels mobile app.

---

## Project Structure

- **api/models/**: Models for different parts of the app (User, Onboarding, etc.)
- **api/views/**: API endpoints (views) for onboarding, registration, etc.
- **api/serializers/**: Serializers for transforming model data into JSON responses.
- **api/urls.py**: URLs for the API endpoints.
- **Victory ReelsBackend/settings.py**: Project settings, including REST framework configuration.

---

## Setup Instructions

1. **Clone the repository**

```bash
git clone Victory Reels
cd Victory ReelsBackend
```

2. Create a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
or 
 .\venv\Scripts\Activate.ps1

```

3. **Install dependencies**

```bash
 # Install common Python packages
pip install -r requirements.txt
```

4. **Run Migrations**

- To create migration files (run this only after model changes):

``` bash
py manage.py makemigrations api
py manage.py migrate
```

5. **Run the server**

``` bash
setx DJANGO_MEDIA_ROOT "E:\code\Victory Reels\Victory ReelsBackend\media"
setx VIDEO_PROCESSOR_URL "http://127.0.0.1:8000/process/"

py manage.py runserver 0.0.0.0:8000

```

---

## Testing Onboarding Endpoints

1. Initialize Session

```bash
LOCAL_IP="127.0.0.1"  # or your machine's LAN IP when testing from a phone
# Define the API endpoint with the variable
API_ENDPOINT="http://${LOCAL_IP}:8000/api/token/"
```

- Creates a temporary session ID for the onboarding process.

```bash
SESSION_ID=$(curl -X POST http://${LOCAL_IP}:8000/api/onboarding/initialize/ \
  -H "Content-Type: application/json" | jq -r '.session_id')

echo "Session ID: $SESSION_ID"
```

2. Basic Details

- Submit basic user details like name and birthdate.

```bash
curl -X PUT http://${LOCAL_IP}:8000/api/onboarding/details/$SESSION_ID/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "birthdate": "1990-01-01"
  }'
```

3. Set Username

- Set a unique username for the user.

```bash
curl -X PUT http://${LOCAL_IP}:8000/api/onboarding/username/$SESSION_ID/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "johndoe123"
  }'
```

4. Upload Profile Picture

- Upload a profile picture.

```bash
curl -X PUT http://${LOCAL_IP}:8000/api/onboarding/profile-picture/$SESSION_ID/ \
  -H "Content-Type: multipart/form-data" \
  -F "profile_picture=@/mnt/e/code/Victory Reels/profilepic.jpg"
```

5.Finalize Registration

- Finalize the registration by setting an email and password.

```bash
curl -X PUT http://${LOCAL_IP}:8000/api/onboarding/finalize/$SESSION_ID/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "johndoe123@example.com",
    "password": "strongpassword!123"
  }'
  ```

6. Delete the test data

``` bash
sqlite3 db.sqlite3
delete from api_onboardingprofile;
```

Look at the data in sqlite3

  ```bash
   sqlite3 db.sqlite3
   > .tables
api_challenge                     auth_group
api_challengefeed                 auth_group_permissions
api_challengeparticipant          auth_permission
api_onboardingprofile             authtoken_token
api_onboardingsession             django_admin_log
api_userprofile                   django_content_type
api_userprofile_groups            django_migrations
api_userprofile_user_permissions  django_session

SELECT * FROM api_onboardingprofile;
delete from api_onboardingprofile;
.quit
```

## Generate a JWT

After completing the onboarding process (see the onboarding section for details), use the `/api/token/` endpoint to obtain JWT tokens.

### **1. Obtain JWT Tokens**

Retrieve tokens for authentication using the username and password created during onboarding.

```bash
LOCAL_IP="127.0.0.1"  # or your machine's LAN IP when testing from a phone

# Define the API endpoint with the variable
API_ENDPOINT="http://${LOCAL_IP}:8000/api/token/"


RESPONSE=$(curl -X POST "$API_ENDPOINT" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "johndoe123",
    "password": "strongpassword!123"
  }')

ACCESS_TOKEN=$(echo "$RESPONSE" | jq -r '.access')
echo "Access Token: $ACCESS_TOKEN"
```

## Testing the Challenge endpoints

1. Create Challenge

```bash
curl -X POST http://${LOCAL_IP}:8000/api/challenges/create/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -d '{
    "title": "Pushup Challenge",
    "description": "Perform as many pushups as you can in 30 seconds!",
    "challenge_type": "Pushups",
    "reps_required": 100,
    "daily_reps_required": 30,
    "scoring_type": "Unbroken Streak",
    "start_date": "2025-05-18",
    "end_date": "2025-12-31",
    "start_time": "06:00:00",
    "end_time": "08:00:00",
    "duration": 30,
    "difficulty": "Intermediate",
    "max_participants": 50
  }'

```

2. Add an image to a challenge  
Upload an image when creating a challenge.

```bash
curl -X POST http://${LOCAL_IP}:8000/api/challenges/create/ \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -F "title=Pushup Challenge with Image" \
  -F "description=Challenge with image upload" \
  -F "challenge_type=Pushups" \
  -F "reps_required=20" \
  -F "scoring_type=Unbroken Streak" \
  -F "start_date=2024-12-01" \
  -F "end_date=2024-12-15" \
  -F "start_time=06:00:00" \
  -F "end_time=07:00:00" \
  -F "difficulty=Beginner" \
  -F "max_participants=30" \
  -F "image=@/path/to/image.jpg"

```

3. Retrieve Challenge Details  
Get the details of a specific challenge using its ID.

```bash
curl -X GET http://${LOCAL_IP}:8000/api/challenges/1/ \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

4. List public challenges  
Retrieve a list of public challenges filtered by their status.  

- Upcoming Challenges

```bash
curl -X GET "http://${LOCAL_IP}:8000/api/challenges/public/?status=upcoming" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

- Active Challenges

```bash
curl -X GET "http://${LOCAL_IP}:8000/api/challenges/public/?status=active" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

- Completed Challenges

``` bash
curl -X GET "http://${LOCAL_IP}:8000/api/challenges/public/?status=completed" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

5. List User Challenges  
Retrieve all challenges the current user is involved in.  

```bash
curl -X GET http://${LOCAL_IP}:8000/api/challenges/my/ \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

6. List Friends' Challenges  
Retrieve all challenges that the user's friends are participating in.

```bash
curl -X GET http://${LOCAL_IP}:8000/api/challenges/friends/ \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## Testing Video Upload Endpoint

1. **Upload a Challenge Video**
Use the following `curl` command to upload a video for a specific challenge:

```bash
curl -X POST http://${LOCAL_IP}:8000/api/challenges/3/upload/ \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -F "video_file=@/mnt/e/code/victoryreels/Victory ReelsBackend/media/victory_reels/pushup_test.mp4" \
  -F "caption=First try!"

```

## Video Feed Endpoint

```bash
curl -X GET http://${LOCAL_IP}:8000/<challenge_id>/videos/ \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## Victory Reels Endpoints

### **1. List Victory Reels for a Challenge**

Use the following `curl` command to list victory reels for a challenge:

```bash
curl -X GET http://${LOCAL_IP}:8000/api/challenges/<challenge_id>/victory-reels/ \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

### **2. Upload a Victory Reel for a Challenge**

Use the following `curl` command to upload victory reels for a challenge:

```bash
curl -X POST http://${LOCAL_IP}:8000/api/challenges/<challenge_id>/victory-reels/ \
  -H 'Content-Type: multipart/form-data' \
  -H 'Authorization: Bearer '$ACCESS_TOKEN \
  -F 'video=@./pushup_test.mp4' \
  -F 'caption=This is my victory reel!'
```

## Friend Request Functionality

1. **Send a Friend Request**

Send a friend request to another user by their user ID.

```bash
curl -X POST http://${LOCAL_IP}:8000/api/friends/request/   -H "Authorization: Bearer $ACCESS_TOKEN"   -H "Content-Type: application/json"   -d '{
    "receiver": <receiver_user_id>
  }'
```

Example Response:

```json
{
  "id": 1,
  "sender": "user1",
  "receiver": "user2",
  "status": "pending",
  "created_at": "2025-01-01T10:00:00Z"
}
```

2. **Manage a Friend Request**

Accept or decline a friend request by specifying the action.

```bash
curl -X PATCH http://${LOCAL_IP}:8000/api/friends/manage/<friend_request_id>/   -H "Authorization: Bearer $ACCESS_TOKEN"   -H "Content-Type: application/json"   -d '{
    "action": "accept"  # Options: "accept", "decline"
  }'
```

Example Response for Accepting:

```json
{
  "id": 1,
  "sender": "user1",
  "receiver": "user2",
  "status": "accepted",
  "created_at": "2025-01-01T10:00:00Z"
}
```

3. **List Friends**

Retrieve the list of friends for the logged-in user.

```bash
curl -X GET http://${LOCAL_IP}:8000/api/friends/list/   -H "Authorization: Bearer $ACCESS_TOKEN"
```

Example Response:

```json
[
  {
    "id": 1,
    "user1": "user1",
    "user2": "user2",
    "created_at": "2025-01-01T11:00:00Z"
  }
]
```

---

## Friends Feed and Victory Reels

1. **List Friends' Challenge Feed Posts**

Retrieve all feed posts made by your friends across all challenges.

```bash
curl -X GET http://${LOCAL_IP}:8000/api/challenges/friends/feed/   -H "Authorization: Bearer $ACCESS_TOKEN"
```

Example Response:

```json
[
  {
    "id": 1,
    "challenge": 1,
    "user": "user2",
    "caption": "My workout for today!",
    "image": "http://${LOCAL_IP}:8000/media/feed_images/workout.jpg",
    "video": null,
    "created_at": "2025-01-01T12:00:00Z"
  }
]
```

2. **List Friends' Victory Reels**

Retrieve all victory reels created by your friends across all challenges.

```bash
curl -X GET http://${LOCAL_IP}:8000/api/challenges/friends/victory-reels/   -H "Authorization: Bearer $ACCESS_TOKEN"
```

Example Response:

```json
[
  {
    "id": 1,
    "challenge": 1,
    "user": "user2",
    "video": "http://${LOCAL_IP}:8000/media/victory_reels/video.mp4",
    "caption": "This was tough, but I did it!",
    "created_at": "2025-01-01T13:00:00Z"
  }
]
```

---

## Testing Friend Request and Friends Views

To test the friend request functionality and views for friends' feeds and victory reels, follow these steps:

1. **Send Friend Request**

```bash
curl -X POST http://${LOCAL_IP}:8000/api/friends/request/   -H "Authorization: Bearer $ACCESS_TOKEN"   -d '{
    "receiver": <receiver_user_id>
  }'
```

2. **Accept Friend Request**

```bash
curl -X PATCH http://${LOCAL_IP}:8000/api/friends/manage/<friend_request_id>/   -H "Authorization: Bearer $ACCESS_TOKEN"   -d '{"action": "accept"}'
```

3. **Retrieve Friends' Feed Posts**

```bash
curl -X GET http://${LOCAL_IP}:8000/api/challenges/friends/feed/   -H "Authorization: Bearer $ACCESS_TOKEN"
```

4. **Retrieve Friends' Victory Reels**

```bash
curl -X GET http://${LOCAL_IP}:8000/api/challenges/friends/victory-reels/   -H "Authorization: Bearer $ACCESS_TOKEN"
```

## Additional Notes

### Endpoint Details

#### Friend Request Management

- `/api/friends/request/`: Send a friend request.
- `/api/friends/manage/<id>/`: Accept or decline a friend request.
- `/api/friends/list/`: List all friends.

#### Friends Feed and Victory Reels

- `/api/challenges/friends/feed/`: List all feed posts from friends.
- `/api/challenges/friends/victory-reels/`: List all victory reels from friends.

### Testing

Run all tests with SQLite (no Postgres required):

```bash
python manage.py test --settings=RepBattleBackend.settings_test
```

To run a specific test module:

```bash
python manage.py test api.tests.test_security --settings=RepBattleBackend.settings_test
python manage.py test api.tests.test_serializer_validation --settings=RepBattleBackend.settings_test
python manage.py test api.tests.test_models --settings=RepBattleBackend.settings_test
```

When running against a live Postgres instance (CI / staging), omit the `--settings` flag and ensure DB env vars are set.

---

### Profile Management Endpoitns

1. Fetch User Profile

```bash
curl -X GET http://${LOCAL_IP}:8000/api/user/profile/ \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

2. Update User Profile

```bash
curl -X PUT http://${LOCAL_IP}:8000/api/user/profile/ \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -F "first_name=John" \
  -F "last_name=Doe" \
  -F "bio=Fitness enthusiast" \
  -F "profile_picture=@/path/to/new_profile_pic.jpg"
```

3. Change Password

``` bash
curl -X POST http://${LOCAL_IP}:8000/api/user/change-password/ \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "old_password": "strongpassword!123",
    "new_password": "newsecurepassword!456"
  }'
```

```bash
curl -X POST http:///process/ \
  -H "Content-Type: application/json" \
  -d '{"video_id":1,"challenge_id":4,"video_path":"/mnt/e/code/Victory Reels/Victory ReelsBackend/media/victory_reels/pushup_test.mp4","filename":"pushup_test.mp4"}'
```
