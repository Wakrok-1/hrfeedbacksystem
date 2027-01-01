# Health check, December 2026

A test of the whole system (API, website, phone and laptop) on a local copy with demo data.
The live site and live database were not touched.

## Branches

Each one contains the one before it. Merge the last one to get everything.

1. `feature/health-check`: backend fixes
2. `feature/ux-fixes`: every screen on phone and laptop
3. `feature/package-updates`: new versions of the website packages

## Results

| Test | Before | After |
| --- | --- | --- |
| API checks | 248 of 290 | 291 of 291 |
| Browser steps, laptop | not measured | 46 of 46 |
| Browser steps, phone | not measured | 46 of 46 |
| TypeScript errors | 12 | 0 |
| Known problems in website packages | 17 | 0 |

The AI, email and file storage were stand-ins in these tests. The real ones still need one try.

## Fewer database queries (1 January 2027)

Found by comparing the code with a review of another project. Measured with 30 vendors, and the
numbers on every page stayed the same.

| Page | Before | After |
| --- | --- | --- |
| Vendor performance | 122 queries, 4 more for each vendor | 4 |
| Sentiment, 9 departments | 22, 2 more for each department | 5 |
| Vendor home | 10 | 2 |
| Superadmin numbers | 7 | 3 |
| Admin case list | 8 | 5 |

- Dates outside 2000 to 2100 and very large page numbers now get a clear message, not error 500.
- An admin no longer gets the department numbers of other plants.

## Decisions

- **The reference number shows only the status.** Numbers go up by one, so anyone could read
  the HR reply of a colleague. The private link still shows everything.
- **A vendor does not see who complained**, and does not get internal notes.
- **Only a superadmin can set Resolved or Closed.** An admin sends the case for approval.
- **The required fields in the form are really required.** Driver name and plate became optional,
  because a worker may not know them.
- **Shifts and days in the analytics use Malaysian time**, not server time.
- **The demo vendor cases are no longer added at every start.** Run `seed_vendor_complaints.py` by hand.
- **The build also checks the types**, so a type error now stops a release.

## Before going live

1. Check that the Render start command has no `seed_vendor_complaints.py`.
2. Login cookies were once saved in this public repository and stay in its history.
   Set a new `SECRET_KEY` on Render, which makes every old cookie worthless.
3. The login page shows demo accounts with passwords, including the superadmin.
   Remove them before real complaints come in.
4. Try to log in on an iPhone. Safari blocks cookies from another domain, and the API is on another
   domain. If it fails, let Vercel pass `/api/*` on to Render and leave `VITE_API_URL` empty.
5. Send one complaint with the real AI and check the label, the priority and the email.

## Not built yet

- Reminders to vendors and emails when a case is late
- Departments, Reports and Profile (shown as "Soon" in the menu)
