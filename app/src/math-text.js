// Display-only math formatting: turn `x^3`, `x^{-1}`, `x^{n+1}` into superscript
// segments. The stored/transmitted text is never changed by this helper.
export function splitMath(text) {
  const source = String(text ?? '')
  const parts = []
  let buffer = ''
  let index = 0

  const flush = () => {
    if (buffer) {
      parts.push({ type: 'text', value: buffer })
      buffer = ''
    }
  }

  while (index < source.length) {
    const char = source[index]
    if (char === '^' && index + 1 < source.length) {
      let end = -1
      let sup = ''
      const next = source[index + 1]
      if (next === '{') {
        const close = source.indexOf('}', index + 2)
        if (close > index + 2) {
          sup = source.slice(index + 2, close)
          end = close
        }
      } else {
        const match = /^(?:-?\d+|[A-Za-z])/.exec(source.slice(index + 1))
        if (match) {
          sup = match[0]
          end = index + match[0].length
        }
      }
      if (end !== -1) {
        flush()
        parts.push({ type: 'sup', value: sup })
        index = end + 1
        continue
      }
    }
    buffer += char
    index += 1
  }
  flush()
  return parts
}
