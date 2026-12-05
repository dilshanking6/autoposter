# the._unfiltered_mind — Auto Reels Bot v4

Long Hinglish explainer reels: ek hi Gemini voice (Charon) + emotion, photos, stickers, SFX + catchy BGM, zoom/scroll motion.
Comment "PDF"/"LINK" => DM me resource. Instagram data se bot khud seekhta hai.

## Folder map
config.json                          channel_name, voice, slots
remotion/public/logo.png             channel logo (header me)
pipeline/                            engine
remotion/src/                        video design
assets/library/                      images/materials/search-cache (git me save, dobara use hota hai)
data/                                state, playbook, topics, sources, errors (bot khud update karta hai)
tests/smoke_test.py                  offline test (auto-fix patch isi se verify hota hai)
.github/workflows/                   daily-reel, inbox, refresh-token, improve

## Secrets
IG_ACCESS_TOKEN, CLOUDINARY_URL, GEMINI_API_KEY (voice + script), GROQ_API_KEY, optional OPENROUTER_API_KEY, PEXELS_API_KEY, GH_PAT

## One-time repo settings
Settings > Pages > main /docs
Settings > Actions > General > "Allow GitHub Actions to create and approve pull requests" (auto-fix PR ke liye)
