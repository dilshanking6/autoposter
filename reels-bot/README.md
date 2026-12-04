# Auto Reels Bot (free, GitHub Actions)

Daily 1-2 Hindi reels: topic (Groq/Gemini/OpenRouter) -> male Hindi voice (edge-tts) -> clean BGM ->
Remotion render (kinetic / explainer / cinematic) -> Cloudinary -> Instagram Graph API.
Instagram insights se bot seekhta hai ki kaunsa niche, template aur time best chal raha hai (data/state.json).

Setup: `config.json` me `channel_name` badlo, `remotion/public/logo.svg` apne logo se replace karo,
GitHub Secrets daalo, phir Actions > Daily Reel > Run workflow > dry_run se test karo.
