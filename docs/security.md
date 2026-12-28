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

## Fixed on `feature/security-audit`

| Level | Problem | Fix |
| --- | --- | --- |
| **High** | The login page showed a "Dev — quick fill" panel listing every demo account **with its password**, including `superadmin@jabil.com` / `Admin@1234`. It had no environment check, so it shipped to the live site — anyone opening the login page could read the superadmin password and sign in. | The panel is now gated behind `import.meta.env.DEV`. It appears only while running `npm run dev` locally; the production build drops it entirely (checked: 0 credentials in the built files). |

## Needs Raimi (live access — can't be done from here)

These matter most **because** the password above was public and is the seed
default.

1. **Rotate the superadmin password** away from `Admin@1234`. It was on the
   login page, in the seed files, and in git history. Change it in the live
   database (and any other account still on a seed password).
2. **Set a new `SECRET_KEY` on Render.** Old signed login cookies are in the
   repo history (`cookies.txt`); a weak key could be cracked offline from them.
   A new key also makes every old cookie worthless.
3. Confirm the Render start command does **not** run `seed_vendor_complaints.py`.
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
