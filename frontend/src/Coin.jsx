const RING_SIZE = 8;

export function Coin({ size = 80 }) {
  return (
    <img
      src="/coins/pisces.webp"
      width={size}
      height={size}
      alt=""
      draggable="false"
      className="coin-img"
    />
  );
}

export function CoinRing() {
  const step = 360 / RING_SIZE;
  return (
    <div className="coin-ring" aria-hidden="true">
      <div className="coin-ring-spin">
        {Array.from({ length: RING_SIZE }, (_, i) => (
          <div
            key={i}
            className="coin-slot"
            style={{ transform: `rotate(${i * step}deg) translateY(-100px)` }}
          >
            <div className="coin-fly" style={{ animationDelay: `${0.6 + i * 0.09}s` }}>
              <Coin size={84} />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}