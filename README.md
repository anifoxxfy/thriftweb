# GRAILCLUB — thrift & grail marketplace

Neo-brutalist storefront (customer and seller sides) on a Python backend.

- **Database:** Supabase Postgres
- **Sign-in:** Google, through Supabase Auth
- **Photos and PDFs:** Backblaze B2, private bucket with temporary links (WebP photos, max 1000px)
- **Hosting:** Render (free or paid web service), with the code in GitHub

The design, theme, logos and layout are final. Only the backend and the sign-in wiring changed.

## What is where

| Path | Purpose |
| --- | --- |
| `app/main.py` | All API routes, sign-in routes, cleanup route |
| `app/auth.py` | Google sign-in (PKCE), session cookies, token refresh |
| `app/accounts.py` | Turns a Google account into a customer, and a seller if its email is in `SELLER_EMAILS` |
| `app/media.py` | Photo checks, WebP compression, Backblaze B2 upload, delete and temporary links |
| `app/maintenance.py` | Removes old sold-listing photos (keeps the cover photo) |
| `app/models.py` | Database tables |
| `app/config.py` | Reads every setting from environment variables |
| `static/` | Front end (unchanged except the sign-in button and the Seller switch) |

## 1. Supabase (database and Google sign-in)

1. Create a project at supabase.com (region: Mumbai if available).
2. **Connect > Transaction pooler**: copy the URI and put your database password in it. This is `DATABASE_URL`.
3. **Project Settings > API**: copy the Project URL (`SUPABASE_URL`) and the publishable key (`SUPABASE_PUBLISHABLE_KEY`). Do not use the secret key here.
4. **Authentication > URL Configuration**:
   - Site URL: `https://thriftweb.onrender.com`
   - Redirect URLs: add `https://thriftweb.onrender.com/auth/callback` and `http://localhost:8000/auth/callback`
5. **Authentication > Sign In / Providers > Google**: turn it on and paste the Client ID and Client Secret from step 2 below.

The tables are created automatically the first time the app starts. Row Level Security is switched on for every table, so the public Supabase API cannot read them. Only the backend can.

## 2. Google Cloud (OAuth client)

1. console.cloud.google.com > create a project > **APIs & Services > OAuth consent screen**: app name `GRAILCLUB`, your email, and add your test Gmail accounts under **Test users** while the app is in Testing mode.
2. **Credentials > Create credentials > OAuth client ID > Web application**.
3. **Authorized redirect URI:** `https://YOUR-PROJECT-REF.supabase.co/auth/v1/callback` (the exact URL is shown in Supabase under Google provider).
4. Copy the Client ID and Client Secret into Supabase (step 1.5).

## 3. Backblaze B2 (photo storage)

1. Sign up at backblaze.com and open **B2 Cloud Storage > Buckets**. Create a bucket named `Public-photo-listing` (or any name you like). Keep the bucket type **Private**. Photos are shown to visitors through temporary links, so the bucket never needs to be public.
2. Note the **Endpoint** shown for the bucket, for example `s3.us-east-005.backblazeb2.com`. Use it with `https://` in front.
3. Go to **Application Keys > Add a New Application Key**. Name it `thriftweb`, restrict it to your bucket, and give it **Read and Write** access. Copy the **keyID** and the **applicationKey** immediately. The application key is shown only once.

## 4. Render (hosting)

1. Put the project in a GitHub repository (see "Updating the site" below).
2. Render > **New > Web Service** > connect the repository.
   - Runtime: Python
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
3. **Environment**: add every variable from `.env.example` with your real values:

| Variable | Example | Notes |
| --- | --- | --- |
| `DATABASE_URL` | from Supabase | password included |
| `SUPABASE_URL` | `https://xxxx.supabase.co` | |
| `SUPABASE_PUBLISHABLE_KEY` | `sb_publishable_...` | publishable key only |
| `APP_URL` | `https://thriftweb.onrender.com` | your Render address or your own domain |
| `ADMIN_EMAILS` | `you@gmail.com` | comma-separated; can upload policy PDFs and sell |
| `SELLER_EMAILS` | `test-seller@gmail.com` | comma-separated; sees the Seller switch |
| `B2_ENDPOINT` | `https://s3.us-east-005.backblazeb2.com` | from step 3 |
| `B2_BUCKET` | `Public-photo-listing` | the bucket name exactly |
| `B2_KEY_ID` / `B2_APPLICATION_KEY` | from step 3 | |
| `CLEANUP_TOKEN` | a long random string | used by the daily cleanup below |

4. **Deploy.** Check the **Logs** tab: you should see the app start with no errors.
5. Open the Render address. The page should look exactly as before.

Notes on the free Render plan: it sleeps after about 15 minutes without visitors, so the first load after a pause takes 30–60 seconds. Files written to the server's disk are lost on every redeploy, which is why photos and the database live in Backblaze and Supabase.

## 5. Daily cleanup (optional, recommended)

Sold listings keep only their cover photo after 30 days (order history still shows it). To run this every day, create a free job at cron-job.org (or any scheduler):

- URL: `https://thriftweb.onrender.com/internal/cleanup`
- Method: `POST`
- Header: `X-Cleanup-Token: <your CLEANUP_TOKEN value>`

The app also runs it once each time it starts.

## 6. Testing checklist

**As a customer (signed-out, then signed-in with a non-seller Gmail):**
- Open the page while signed out. The Seller switch must **not** appear.
- Press and hold the logo (or use the Account button). Press "Sign In as @guest". You are sent to Google and come back signed in.
- Account drawer shows your name and email. Edit profile and save.
- Add an item to the bag. Checkout with a signed-in account places an order. Checkout while signed out is blocked.
- Place a bid on a bid item (signed-in only).
- The Seller switch still must not appear, even after reloading.

**As a seller (a Gmail listed in `SELLER_EMAILS`):**
- The Seller switch appears. Open Seller mode: dashboard, listings, orders, payouts, drops and profile should load.
- Create a listing with 10 photos (stored in Backblaze B2, converted to WebP). Check it shows on the home page and in search.
- Try to publish with fewer than 10 photos: it must be refused.
- Accept a bid, and move an order through Pending → Processing → Shipped → Delivered.
- Save bank details. Bank details must show only in your own seller view.

**Security spot checks (as a customer):**
- Visit `https://thriftweb.onrender.com/api/bootstrap` in a browser. It must not contain any seller bank details.
- Visit `https://thriftweb.onrender.com/api/sellers/1/payouts`: it must be refused (403).

## Updating the site

Use **GitHub Desktop** (no upload limit): clone the repo, copy the new files over the old ones, write a short summary, press Commit, then Push. Render redeploys automatically within a couple of minutes.

## Known limits (to decide later)

- Only one admin and sellers are set by email in `ADMIN_EMAILS` and `SELLER_EMAILS`. There is no admin screen yet.
- Payments are a sandbox placeholder. Real payouts need a payment gateway (Razorpay or Stripe).
- Bank details are stored in plain text in Supabase. Encrypting them is a good next step.
- Listing bootstrap sends every active listing in one response. Once there are many listings, the page will get heavier; splitting it into pages is the next performance step.
- The customer account drawer shows "Sign In as @guest" to visitors, because the existing wording is kept.
