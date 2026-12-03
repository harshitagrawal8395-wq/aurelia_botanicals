# Aurelia Botanicals — Cosmetics Store Web Application

A complete, deployment-ready Python/Flask cosmetics storefront built for **Render** (matching your `little-text-hub.onrender.com` deployment workflow).

## Included Features
1. **Sign-Up Prompt on Entry / Login:** Visiting `/` automatically opens the Sign-Up / Log-In portal first so new visitors register before browsing, while existing members can toggle directly to Log In.
2. **Excel File Storage (`data/store_records.xlsx`):** Every user sign-up (`Users` tab) and payment (`Orders` tab) is automatically written to a styled `.xlsx` workbook, downloadable anytime via the **Excel Data** button in the top navigation bar.
3. **Foreground Navigation Tabs:** Instant switching across *Shop Collection*, *Skincare*, *Makeup*, *₹1 Trial Deals*, *My Orders*, and *About & Contact*.
4. **About Tab with Navigational Email:** Includes direct clickable `mailto:` links (`care@aureliabotanicals.in`, `orders@aureliabotanicals.in`, `partnerships@aureliabotanicals.in`) plus a quick subject/body email launcher.
5. **Working ₹1+ Payment Checkout:** Supports payments starting at **₹1.00** (and any custom amount >= ₹1). Works out-of-the-box with built-in instant checkout, and automatically switches to live **Razorpay** when `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` are added in Render Environment Variables.

## How to Publish Live on Render
1. Push this folder to a GitHub repository.
2. Go to [Render Dashboard](https://dashboard.render.com/) -> **New +** -> **Web Service** (or **Blueprint** using `render.yaml`).
3. Connect your repository:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
4. Click **Deploy Web Service** — your live URL will be ready in ~2 minutes.
