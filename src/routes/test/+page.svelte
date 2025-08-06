<script>
    import { onMount } from 'svelte';
    import { getGameData, getGameHistory } from '$lib/api.js';
    
    let gameData = null;
    let loading = true;
    let error = null;
    
    onMount(async () => {
        try {
            // Test with Team Fortress 2
            gameData = await getGameData(440);
            loading = false;
        } catch (e) {
            error = e.message;
            loading = false;
        }
    });
</script>

<div class="min-h-screen bg-gray-950 text-white p-8">
    <div class="container mx-auto">
        <h1 class="text-3xl font-bold mb-8 text-pink-500">API Connection Test</h1>
        
        {#if loading}
            <p class="text-gray-400">Loading real Steam data...</p>
        {:else if error}
            <p class="text-red-500">Error: {error}</p>
        {:else if gameData}
            <div class="bg-gray-900 p-6 rounded-lg border border-gray-800">
                <h2 class="text-2xl font-bold mb-4">{gameData.name}</h2>
                <div class="grid grid-cols-2 gap-4 mb-4">
                    <div>
                        <p class="text-gray-400">Current Players</p>
                        <p class="text-3xl font-mono text-pink-500">{gameData.current_players.toLocaleString()}</p>
                    </div>
                    <div>
                        <p class="text-gray-400">Price</p>
                        <p class="text-2xl">{gameData.price}</p>
                    </div>
                </div>
                <img src={gameData.header_image} alt={gameData.name} class="w-full rounded-lg shadow-lg" />
                <p class="text-xs text-gray-500 mt-4">Last updated: {new Date(gameData.last_updated).toLocaleString()}</p>
            </div>
        {/if}
        
        <a href="/" class="inline-block mt-8 text-pink-500 hover:text-pink-400">← Back to Home</a>
    </div>
</div>