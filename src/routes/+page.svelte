<script>
  const features = [
    "📊 Consolidated analytics for Steam & Itch.io",
    "🔔 Discord alerts for milestones & updates",
    "📈 Simple daily growth summaries",
    "🧠 AI-powered insights (coming soon!)",
  ];
</script>

<section class="min-h-screen bg-gray-950 text-white flex flex-col justify-center items-center px-6 text-center">
  <h1 class="text-4xl sm:text-6xl font-bold mb-4 text-pink-500">DevPulse</h1>
  <p class="text-lg sm:text-xl mb-6 max-w-xl text-gray-300">Keep your hand on the pulse of your game’s growth.</p>

  <ul class="space-y-2 text-sm sm:text-base mb-8 text-left text-gray-300">
    {#each features as feature}
      <li class="flex items-center gap-2">
        <span>✅</span> <span>{feature}</span>
      </li>
    {/each}
  </ul>

  <a href="/dashboard" class="bg-pink-500 hover:bg-pink-600 text-white px-6 py-2 rounded-xl shadow-lg transition">
    Launch Dashboard
  </a>
</section>
