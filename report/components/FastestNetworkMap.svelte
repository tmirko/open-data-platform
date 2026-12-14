<script>
	import { QueryLoad } from '@evidence-dev/core-components';
	import geojson from './federal_states.geojson?raw';
	import a1Logo from './logos/a1.png';
	import magentaLogo from './logos/magenta.svg';
	import dreiLogo from './logos/drei.svg';

	/** One row per federal state x network operator: state_key, network_operator, median_download_mbit, test_count,
	 * low_count, and per state fastest_network (null if undecided), runner_up and margin_mbit. */
	export let data;

	// Brand colours: A1's and Magenta's from their websites, Drei's CI blue from its media centre.
	const operators = [
		{ name: 'A1', colour: '#DA291C', logo: a1Logo },
		{ name: 'Magenta', colour: '#E20074', logo: magentaLogo },
		{ name: 'Drei', colour: '#00A0D2', logo: dreiLogo }
	];
	const operatorByName = Object.fromEntries(operators.map((o) => [o.name, o]));

	// Equirectangular projection, x shrunk by cos(latitude) at Austria's middle: close enough for one small country.
	const { features } = JSON.parse(geojson);
	const polygons = (g) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates);
	const points = features.flatMap((f) => polygons(f.geometry).flat(2));
	const lons = points.map((p) => p[0]);
	const lats = points.map((p) => p[1]);
	const kx = Math.cos((47.6 * Math.PI) / 180);
	const west = Math.min(...lons);
	const north = Math.max(...lats);
	const width = 1000;
	const scale = width / ((Math.max(...lons) - west) * kx);
	const height = Math.ceil((north - Math.min(...lats)) * scale);
	const project = ([lon, lat]) => [(lon - west) * kx * scale, (north - lat) * scale];
	const states = features.map(({ properties: p, geometry }) => ({
		key: p.state_key,
		name: p.federal_state,
		d: polygons(geometry)
			.flat()
			.map((ring) => 'M' + ring.map((pt) => project(pt).map((v) => v.toFixed(1)).join(',')).join('L') + 'Z')
			.join(''),
		label: project([p.label_lon, p.label_lat])
	}));

	const groupByState = (rows) => {
		const byState = {};
		for (const row of rows) (byState[row.state_key] ??= []).push(row);
		return byState;
	};
	const mbit = (v) => (v == null ? '–' : v.toFixed(1));
	// A near-tie still has a fastest network, so a lead under 0.1 Mbit/s must not read as 0.0.
	const lead = (v) => (v >= 0.1 ? v.toFixed(1) : v.toPrecision(1));

	// Logos sit on a white badge so they stay legible on their own brand colour and in tiny Vienna,
	// with a radius of at least 18 screen pixels however narrow the map is drawn.
	let clientWidth;
	$: badge = Math.max(28, (18 * width) / (clientWidth || width));
	let active;
</script>

<QueryLoad {data} let:loaded height={500}>
	{@const byState = groupByState(loaded)}
	{@const fastestIn = (s) => operatorByName[byState[s.key]?.[0].fastest_network]}
	<figure>
		<div class="map" bind:clientWidth>
			<svg viewBox="0 0 {width} {height}" aria-label="Fastest network per federal state">
				<defs>
					<pattern id="undecided" patternUnits="userSpaceOnUse" width="10" height="10" patternTransform="rotate(45)">
						<rect width="10" height="10" fill="#d4d4d4" />
						<line y2="10" stroke="#a3a3a3" stroke-width="4" />
					</pattern>
				</defs>
				{#each states as s (s.key)}
					<path
						role="button"
						tabindex="0"
						aria-label={s.name}
						d={s.d}
						fill={fastestIn(s)?.colour ?? 'url(#undecided)'}
						on:mouseenter={() => (active = s)}
						on:mouseleave={() => (active = undefined)}
						on:focus={() => (active = s)}
						on:blur={() => (active = undefined)}
					/>
				{/each}
				{#each states as s (s.key)}
					{@const fastest = fastestIn(s)}
					{#if fastest}
						<g class="badge">
							<circle cx={s.label[0]} cy={s.label[1]} r={badge} stroke={fastest.colour} />
							<image
								role="img"
								aria-label="{fastest.name} logo in {s.name}"
								href={fastest.logo}
								x={s.label[0] - badge * 0.7}
								y={s.label[1] - badge * 0.7}
								width={badge * 1.4}
								height={badge * 1.4}
							/>
						</g>
					{/if}
				{/each}
			</svg>
			{#if active}
				{@const rows = byState[active.key] ?? []}
				<div
					role="tooltip"
					style="left: {(active.label[0] / width) * 100}%; top: {((active.label[1] + badge) / height) * 100}%; transform: translateX(-{(active.label[0] / width) * 100}%)"
				>
					<strong>{active.name}</strong>
					<table>
						<tr><th>Network operator</th><th>Median download</th><th>5G tests</th></tr>
						{#each rows as row}
							<tr>
								<td>{row.network_operator}</td>
								<td>{mbit(row.median_download_mbit)} Mbit/s</td>
								<td>{row.test_count.toLocaleString('en')} {row.low_count}</td>
							</tr>
						{/each}
					</table>
					{#if rows[0]?.fastest_network}
						<p>{rows[0].fastest_network} leads {rows[0].runner_up} by {lead(rows[0].margin_mbit)} Mbit/s</p>
					{:else}
						<p>Undecided</p>
					{/if}
				</div>
			{/if}
		</div>
		<ul aria-label="Legend">
			{#each operators as o}
				<li><svg viewBox="0 0 10 10"><rect width="10" height="10" fill={o.colour} /></svg>{o.name}</li>
			{/each}
			<li>
				<svg viewBox="0 0 10 10"><rect width="10" height="10" fill="url(#undecided)" /></svg>Undecided: a network
				operator has fewer than 100 5G tests, or the top medians tie
			</li>
		</ul>
	</figure>
</QueryLoad>

<style>
	.map {
		position: relative;
	}
	/* Vorarlberg's badge reaches past the map's west edge when the map is narrow. */
	svg {
		overflow: visible;
	}
	path {
		stroke: white;
		stroke-width: 1.5;
		outline: none;
	}
	path:hover,
	path:focus {
		stroke: #262626;
		stroke-width: 2.5;
	}
	.badge {
		pointer-events: none;
	}
	circle {
		fill: white;
		stroke-width: 3;
	}
	[role='tooltip'] {
		position: absolute;
		pointer-events: none;
		z-index: 10;
		background: white;
		border: 1px solid #d4d4d4;
		border-radius: 4px;
		padding: 0.5rem 0.75rem;
		font-size: 0.875rem;
		white-space: nowrap;
		box-shadow: 0 2px 6px rgb(0 0 0 / 0.15);
	}
	th,
	td {
		padding: 0 0.5rem 0 0;
		text-align: left;
	}
	ul {
		display: flex;
		flex-wrap: wrap;
		gap: 0.25rem 1.25rem;
		font-size: 0.875rem;
	}
	li {
		display: flex;
		align-items: center;
		gap: 0.375rem;
	}
	li svg {
		width: 1rem;
		height: 1rem;
	}
</style>
