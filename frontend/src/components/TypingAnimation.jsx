import { useEffect, useState } from 'react';

export default function TypingAnimation({
  text = '',
  speed = 24,
  className = '',
  showCursor = true,
  onDone,
}) {
  const [displayed, setDisplayed] = useState('');

  useEffect(() => {
    setDisplayed('');
    if (!text) return undefined;
    let index = 0;
    const timer = setInterval(() => {
      index += 1;
      setDisplayed(text.slice(0, index));
      if (index >= text.length) {
        clearInterval(timer);
        if (onDone) onDone();
      }
    }, speed);
    return () => clearInterval(timer);
  }, [text, speed, onDone]);

  return (
    <span className={className}>
      {displayed}
      {showCursor && (
        <span className="cursor-blink ml-1 inline-block h-[1em] w-[0.5em] rounded-sm bg-[#111111] align-middle" />
      )}
    </span>
  );
}
