# Auto Reels Bot v2 (free, GitHub Actions)

Long (90-130s) Hinglish explainer reels: hook -> series intro -> deep chapters -> recap -> CTA.
Topics: exam formulas, business, inventions, apps, GitHub repos, web dev, AI agents, AI launches.
Instagram insights se bot seekhta hai kaunsi category/style/time best hai.
Comment "PDF"/"LINK" => official Private Reply se DM me PDF/link. Comments aur DMs ka auto-reply bhi.

## File map (kaunsi file kahan)
config.json                      <- channel_name badlo (root folder)
remotion/public/logo.svg         <- apna logo (same naam se replace)
.github/workflows/daily-reel.yml <- video banana + post
.github/workflows/inbox.yml      <- har 15 min comment/DM
.github/workflows/refresh-token.yml <- token auto-refresh
pipeline/*.py                    <- poora engine (edit zaroorat nahi)
remotion/src/**                  <- video design (scenes)
data/state.json, data/inbox.json <- bot ki memory (khud update hoti hai)
docs/                            <- PDFs (GitHub Pages isi se serve hota hai)

## Secrets (Settings > Secrets and variables > Actions)
Zaroori: IG_ACCESS_TOKEN, CLOUDINARY_URL, GROQ_API_KEY ya GEMINI_API_KEY (dono best)
Optional: OPENROUTER_API_KEY, GH_PAT (token auto-refresh), IG_USER_ID (nahi daloge to auto mil jata hai)

## Pages: Settings > Pages > Deploy from a branch > main > /docs
## Test: Actions > Daily Reel > Run workflow > dry_run = true
