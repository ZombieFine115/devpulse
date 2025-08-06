
<script>
  import { createEventDispatcher } from 'svelte';

  const dispatch = createEventDispatcher();
  
  let platform = 'steam';
  let steamAppId = '';
  let itchUsername = '';
  let itchGameName = '';
  let loading = false;
  let error = '';

  async function addGame() {
    error = '';
    
    if (platform === 'steam') {
      if (!steamAppId.trim()) {
        error = 'Please enter a Steam App ID';
        return;
      }
      
      loading = true;
      try {
        const res = await fetch(`http://localhost:8000/api/games/${steamAppId}/track`, {
          method: 'POST'
        });
        
        if (!res.ok) {
          const data = await res.json();
          throw new Error(data.detail || 'Failed to add game');
        }
        
        dispatch('added');
      } catch (e) {
        error = e.message;
      } finally {
        loading = false;
      }
      
    } else if (platform === 'itch') {
      if (!itchUsername.trim() || !itchGameName.trim()) {
        error = 'Please enter both username and game name';
        return;
      }
      
      loading = true;
      try {
        // First fetch the game data to verify it exists
        const res = await fetch(`http://localhost:8000/api/itch/${itchUsername}/${itchGameName}`);
        
        if (!res.ok) {
          const data = await res.json();
          throw new Error(data.detail || 'Game not found on Itch.io');
        }
        
        // For now, just close the modal as we don't have itch tracking in DB yet
        // In production, you'd add a tracking endpoint for Itch games
        dispatch('added');
        
      } catch (e) {
        error = e.message;
      } finally {
        loading = false;
      }
    }
  }
</script>

<div class="fixed inset-0 z-50 bg-black/70 flex items-center justify-center px-4">
  <div class="bg-gray-900 text-white rounded-2xl p-6 w-full max-w-md shadow-xl border border-pink-600/30">
    <h2 class="text-xl font-bold mb-4">Add Game to Track</h2>

    <!-- Platform selector -->
    <div class="flex gap-2 mb-4">
      <button
        on:click={() => platform = 'steam'}
        class="flex-1 py-2 rounded-lg transition-colors {platform === 'steam' ? 'bg-pink-600' : 'bg-gray-800 hover:bg-gray-700'}"
      >
        🎮 Steam
      </button>
      <button
        on:click={() => platform = 'itch'}
        class="flex-1 py-2 rounded-lg transition-colors {platform === 'itch' ? 'bg-pink-600' : 'bg-gray-800 hover:bg-gray-700'}"
      >
        🎯 Itch.io
      </button>
    </div>

    <!-- Steam input -->
    {#if platform === 'steam'}
      <div>
        <label class="block text-sm text-gray-400 mb-2">Steam App ID</label>
        <input
          class="w-full mb-2 px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 focus:outline-none focus:ring-2 focus:ring-pink-500"
          type="text"
          placeholder="e.g., 440 for Team Fortress 2"
          bind:value={steamAppId}
        />
        <p class="text-xs text-gray-500 mb-3">
          Find your game's ID in its Steam URL: store.steampowered.com/app/<span class="text-pink-500">440</span>/
        </p>
      </div>
    {/if}

    <!-- Itch.io inputs -->
    {#if platform === 'itch'}
      <div>
        <label class="block text-sm text-gray-400 mb-2">Itch.io Username</label>
        <input
          class="w-full mb-3 px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 focus:outline-none focus:ring-2 focus:ring-pink-500"
          type="text"
          placeholder="e.g., leafo"
          bind:value={itchUsername}
        />
        
        <label class="block text-sm text-gray-400 mb-2">Game Name</label>
        <input
          class="w-full mb-2 px-4 py-2 rounded-lg bg-gray-800 border border-gray-700 focus:outline-none focus:ring-2 focus:ring-pink-500"
          type="text"
          placeholder="e.g., itchio-app"
          bind:value={itchGameName}
        />
        <p class="text-xs text-gray-500 mb-3">
          From URL: <span class="text-pink-500">username</span>.itch.io/<span class="text-pink-500">game-name</span>
        </p>
      </div>
    {/if}

    {#if error}
      <p class="text-red-500 text-sm mb-3">{error}</p>
    {/if}

    <div class="flex justify-end gap-3">
      <button
        on:click={() => dispatch('close')}
        class="bg-gray-700 hover:bg-gray-600 px-4 py-2 rounded text-sm transition-colors"
        disabled={loading}
      >
        Cancel
      </button>

      <button
        on:click={addGame}
        class="bg-pink-600 hover:bg-pink-700 px-4 py-2 rounded text-sm font-semibold transition-colors disabled:opacity-50"
        disabled={loading}
      >
        {loading ? 'Adding...' : 'Add Game'}
      </button>
    </div>
  </div>
</div>