// Display-only math formatting: turn `x^3`, `x^{-1}`, `x^{n+1}` into superscript
// segments. Consecutive exponent chains stay literal to avoid changing meaning.
// The stored/transmitted text is never changed by this helper.
function readExponent(source, index) {
  if (source[index] !== '^' || index + 1 >= source.length) {
    return null
  }
  const next = source[index + 1]
  if (next === '{') {
    const close = source.indexOf('}', index + 2)
    if (close > index + 2) {
      return {
        value: source.slice(index + 2, close),
        end: close,
      }
    }
    return null
  }
  const match = /^(?:-?\d+|[A-Za-z])/.exec(source.slice(index + 1))
  if (!match) {
    return null
  }
  return {
    value: match[0],
    end: index + match[0].length,
  }
}

function consecutiveExponentEnd(source, index) {
  let cursor = index
  let count = 0
  let exponent = readExponent(source, cursor)
  while (exponent) {
    count += 1
    cursor = exponent.end + 1
    if (source[cursor] !== '^') {
      break
    }
    exponent = readExponent(source, cursor)
  }
  return count > 1 ? cursor : -1
}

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
      const chainEnd = consecutiveExponentEnd(source, index)
      if (chainEnd !== -1) {
        buffer += source.slice(index, chainEnd)
        index = chainEnd
        continue
      }
      const exponent = readExponent(source, index)
      if (exponent) {
        flush()
        parts.push({ type: 'sup', value: exponent.value })
        index = exponent.end + 1
        continue
      }
    }
    buffer += char
    index += 1
  }
  flush()
  return parts
}
