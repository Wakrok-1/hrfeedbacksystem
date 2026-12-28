# Security audit, December 2026

Checked: all backend routes, the login/role rules, file upload, the public
tracking page, analytics scoping, and the git history. Attacks ran against a
local copy with demo data, from every role (public, vendor, plant admin,
category admin, superadmin). The live site and live database were not touched.

Automated checks: 46 cross-role/abuse checks, 291 API checks, 46 browser steps
on phone and 46 on laptop — all pass on this branch.

## What was already good

The earlier health-check work already closed most of the holes. Confirmed by
attack:

- A plant admin cannot open, change or export another plant's complaint.
- A category admin only sees their own category.
- An admin cannot set Resolved/Closed directly — a superadmin approves.
- A vendor cannot read or answer a case assigned to another vendor, and never
  sees who complained (no name, email, phone, employee id, or tracking link).
- Reference numbers run in order (CN-001, CN-002), so they can be guessed — but
  guessing one shows only the status, never the reply, files, history or any
  personal detail. The full page needs the private tracking link.
- No cookie, a garbage token, or a token signed with the wrong key are all
  refused.
- A request from a foreign site is blocked (CSRF origin check).
- Login is rate-limited (10/min per address); an account locks after 5 wrong
  passwords and is then refused even with the right one.
- Uploads reject SVG, HTML, executables, and files whose real bytes don't match
  the claimed type.
- The CSV export neutralises spreadsheet formula injection.

## By design (not changed)

- The login page's "Dev — quick fill" panel lists the demo accounts and their
  passwords. This is kept on purpose: the app is a portfolio/interview demo with
  no real data, and the panel makes it quick to sign in while presenting. It is
  left visible. If the app ever holds real complaints, gate this panel behind
  `import.meta.env.DEV` (so only `npm run dev` shows it) and rotate the seeded
  passwords.

## If this ever becomes a real app

Not needed for a demo, listed so it isn't forgotten:

1. Rotate the superadmin password away from the `Admin@1234` seed default.
2. Set a new `SECRET_KEY` on Render; old login cookies sit in the repo history.
3. Confirm the Render start command does not run `seed_vendor_complaints.py`.
4. Log in once on an iPhone (Safari blocks third-party cookies). If it fails,
   let Vercel forward `/api/*` to Render and leave `VITE_API_URL` empty.
5. Send one complaint with the real AI and email keys and check the result.

## Known and left open

- **Notification emails** build HTML by putting the admin's reply text and the
  report summary straight into the page with only line breaks escaped. A crafted
  reply could inject HTML into the email. Low risk — it is the admin's own text,
  sent to the worker who complained — but worth escaping when email is wired up
  for real.
- Old `cookies.txt` and `*.log` files are gitignored now but still sit in the
  history. Rotating `SECRET_KEY` (step 2) is what actually defuses them.
