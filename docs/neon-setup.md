# Moving the database and files to Neon

Supabase lets only two free projects run at once and pauses them after a quiet week.
Neon sleeps after five minutes and wakes up by itself on the next visit.

Do the steps in this order. The old data stays in Supabase, and Neon starts with new demo data.

## 1. Neon

1. Sign up at https://neon.com and create a project. Region: **AWS Asia Pacific (Singapore)**,
   because file storage does not work in every region.
2. Open **Object storage**, click **Create bucket**, name it `hr-feedback` and choose **Public**.
   It has to be public, because the photos open from a plain link. This cannot be changed later.
3. Click **Connect** and copy the **connection string**.
4. In the same window open the **Storage** tab, choose **Parameters only** and copy the four
   `AWS_` values.

## 2. Render, Environment tab

| Name | Value |
| --- | --- |
| `DATABASE_URL` | the connection string, exactly as Neon shows it |
| `AWS_ENDPOINT_URL_S3` | from the Storage tab |
| `AWS_ACCESS_KEY_ID` | from the Storage tab |
| `AWS_SECRET_ACCESS_KEY` | from the Storage tab |
| `AWS_REGION` | `ap-southeast-1` |
| `STORAGE_BUCKET` | `hr-feedback` |
| `SECRET_KEY` | a new long random text |

Delete the three `SUPABASE_` values.

## 3. Render, Settings tab

- Build command:
  `pip install -r requirements.txt && python -m alembic upgrade head && python seed_if_empty.py`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

## 4. Merge and check

Merge the branch. Render builds it, creates the tables and adds the demo data. Then:

1. Open `/health` on the Render address. The first visit can take about a minute.
2. Log in on the website with the quick fill.
3. Send one complaint with a photo and open the photo.
