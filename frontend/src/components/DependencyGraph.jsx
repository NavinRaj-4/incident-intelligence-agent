import { getToneClasses } from '../utils/formatters';

/**
 * Interactive SVG Dependency Graph showing impacted service topology.
 */
export default function DependencyGraph({ graph }) {
  const nodes = graph?.nodes || [];
  const edges = graph?.edges || [];

  if (!nodes.length) {
    return (
      <div className="border border-dashed border-[#00FF66]/35 py-8 text-center text-xs text-[#9EFFA8]/70">
        No dependency topology attached to this report.
      </div>
    );
  }

  // Deterministic circular/layered layout inside SVG viewBox
  const width = 680;
  const height = 280;
  const centerX = width / 2;
  const centerY = height / 2;

  const positioned = nodes.map((node, index) => {
    if (nodes.length === 1) {
      return { ...node, x: centerX, y: centerY };
    }
    const cols = Math.min(3, nodes.length);
    const rows = Math.ceil(nodes.length / cols);
    const col = index % cols;
    const row = Math.floor(index / cols);
    const xStep = width / (cols + 1);
    const yStep = height / (rows + 1);
    return {
      ...node,
      x: xStep * (col + 1),
      y: yStep * (row + 1),
    };
  });

  const nodeById = Object.fromEntries(positioned.map((n) => [n.id, n]));

  return (
    <div className="w-full overflow-x-auto border border-[#00FF66]/30 bg-[#050505] p-2">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full min-w-[520px] h-[250px]"
        role="img"
        aria-label="Service dependency graph"
      >
        <defs>
          <marker
            id="arrow-green"
            markerWidth="8"
            markerHeight="8"
            refX="7"
            refY="4"
            orient="auto"
          >
            <path d="M0,0 L8,4 L0,8 Z" fill="#00FF66" />
          </marker>
        </defs>

        {/* Grid lines */}
        {Array.from({ length: 12 }).map((_, i) => (
          <line
            key={`gx-${i}`}
            x1={i * 60}
            y1={0}
            x2={i * 60}
            y2={height}
            stroke="rgba(0,255,102,0.06)"
            strokeWidth="1"
          />
        ))}
        {Array.from({ length: 6 }).map((_, i) => (
          <line
            key={`gy-${i}`}
            x1={0}
            y1={i * 50}
            x2={width}
            y2={i * 50}
            stroke="rgba(0,255,102,0.06)"
            strokeWidth="1"
          />
        ))}

        {/* Edges */}
        {edges.map((edge, idx) => {
          const from = nodeById[edge.source];
          const to = nodeById[edge.target];
          if (!from || !to) return null;
          const midX = (from.x + to.x) / 2;
          const midY = (from.y + to.y) / 2 - 6;
          return (
            <g key={idx}>
              <line
                x1={from.x}
                y1={from.y}
                x2={to.x}
                y2={to.y}
                stroke="#00FF66"
                strokeOpacity="0.6"
                strokeWidth="1.5"
                strokeDasharray="5 3"
                markerEnd="url(#arrow-green)"
              />
              {edge.label && (
                <text
                  x={midX}
                  y={midY}
                  fill="#9EFFA8"
                  fontSize="9"
                  textAnchor="middle"
                  className="font-mono"
                >
                  {edge.label}
                </text>
              )}
            </g>
          );
        })}

        {/* Nodes */}
        {positioned.map((node) => {
          const tone = getToneClasses(node.status);
          return (
            <g key={node.id} transform={`translate(${node.x - 66}, ${node.y - 24})`}>
              <rect
                width="132"
                height="48"
                fill="#111111"
                stroke={tone.hex}
                strokeWidth="1.5"
              />
              <circle cx="14" cy="15" r="4" fill={tone.hex} />
              <text
                x="25"
                y="18"
                fill={tone.hex}
                fontSize="8.5"
                className="font-mono uppercase"
              >
                {node.type || 'node'}
              </text>
              <text
                x="66"
                y="36"
                fill="#9EFFA8"
                fontSize="10.5"
                fontWeight="600"
                textAnchor="middle"
                className="font-mono"
              >
                {node.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
