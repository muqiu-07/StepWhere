const os = require('node:os')

const originalUserInfo = os.userInfo

os.userInfo = (...args) => {
  try {
    return originalUserInfo(...args)
  } catch {
    return {
      uid: -1,
      gid: -1,
      username: 'user',
      homedir: process.cwd(),
      shell: process.env.COMSPEC || 'cmd.exe',
    }
  }
}
