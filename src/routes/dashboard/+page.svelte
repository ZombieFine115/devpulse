<script>
  import { onMount } from 'svelte';
  import GameCard from '$lib/components/GameCard.svelte';
import AddGameModal from '$lib/components/AddGameModal.svelte';

  let gamesData = [];
  let loading = true;
  let showModal = false;

  async function fetchGames() {
    loading = true;
    try {
      const res = await fetch('http://localhost:8000/api/user/demo/games');
      const data = await res.json();
      // The API returns {user_id: "demo", games: [...]}
      gamesData = data.games || [];
    } catch (e) {
      console.error('Failed to fetch games:', e);
      gamesData = [];
    }
    loading = false;
  }

  async function handleGameAdded() {
    showModal = false;
    await fetchGames(); // Refresh the list
  }

  onMount(fetchGames);
</script>

<div class="min-h-screen bg-gray-950 text-white">
  <!-- Header -->
  <header class="border-b border-gray-800 px-8 py-4 bg-gray-900/80 backdrop-blur sticky top-0 z-10">
    <div class="flex justify-between items-center">
      <h1 class="text-2xl font-bold text-pink-500">DevPulse Dashboard</h1>
      <button
        on:click={() => (showModal = true)}
        class="bg-pink-500 hover:bg-pink-600 px-4 py-2 rounded-lg text-sm font-medium transition-colors"
      >
        + Add Game
      </button>
    </div>
  </header>

  <!-- Main Content -->
  <main class="p-8">
    {#if loading}
      <div class="flex justify-center items-center min-h-[400px]">
        <div class="text-center">
          <div class="animate-pulse text-pink-500 text-lg mb-2">Loading...</div>
          <p class="text-gray-400 text-sm">Fetching your tracked games</p>
        </div>
      </div>
    {:else if gamesData.length === 0}
      <div class="text-center py-16">
        <p class="text-gray-400 mb-4">No games tracked yet!</p>
        <button
          on:click={() => (showModal = true)}
          class="bg-pink-500 hover:bg-pink-600 px-6 py-3 rounded-lg font-medium transition-colors"
        >
          Add Your First Game
        </button>
      </div>
    {:else}
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {#each gamesData as game}
          <GameCard {game} />
        {/each}
      </div>
    {/if}
  </main>

<!-- Add Game Modal -->
{#if showModal}
  <AddGameModal
    on:close={() => (showModal = false)}
    on:added={handleGameAdded}
  />
{/if}
  </div>