import { spawn } from 'node:child_process'
import { createInterface } from 'node:readline'
import { basename, isAbsolute, join } from 'node:path'
import { accessSync, constants, statSync } from 'node:fs'
import { homedir } from 'node:os'
import type { Flight } from '../shared/types'

function executable(path: string) {
  try {
    accessSync(path, constants.X_OK)
    return statSync(path).isFile()
  } catch {
    return false
  }
}

/** Finder and graphical Linux launchers may have a shorter PATH than a terminal. */
export function pythonExecutable(root: string, packaged: boolean): string {
  if (process.platform === 'win32') return packaged ? join(root, 'runtime', 'python.exe') : 'python'
  const locations = process.platform === 'darwin'
    ? ['/opt/homebrew/bin/python3', '/usr/local/bin/python3',
       '/Library/Frameworks/Python.framework/Versions/Current/bin/python3']
    : ['/usr/bin/python3', '/usr/local/bin/python3']
  return locations.find(executable) ?? 'python3'
}

/** Return an absolute executable, never a command string or an app directory. */
export function localXCSoar(path: string): string | undefined {
  if (!isAbsolute(path)) return
  if (process.platform === 'win32') {
    if (!/^[a-z]:\\/i.test(path) || basename(path).toLowerCase() !== 'xcsoar.exe') return
  } else {
    if (process.platform === 'darwin' && basename(path).toLowerCase() === 'xcsoar.app')
      path = join(path, 'Contents', 'MacOS', 'XCSoar')
    if (basename(path).toLowerCase() !== 'xcsoar') return
  }
  return executable(path) ? path : undefined
}

export function defaultXCSoar(root: string, packaged: boolean): string | undefined {
  if (process.platform === 'win32')
    return localXCSoar(join(root, packaged ? 'xcsoar' : 'build/xcsoar-pack', 'XCSoar.exe'))
  const candidates = process.platform === 'darwin'
    ? ['/Applications/XCSoar.app', join(homedir(), 'Applications', 'XCSoar.app')]
    : ['/usr/bin/xcsoar', '/usr/local/bin/xcsoar', '/usr/games/xcsoar', join(homedir(), '.local/bin/xcsoar')]
  return candidates.map(localXCSoar).find(Boolean)
}

export function startEngine(root: string, packaged: boolean) {
  const exe = pythonExecutable(root, packaged)
  const child = spawn(exe, ['-I', '-u', join(root, 'engine', 'replay.py')], { windowsHide: true })
  let stderr = ''
  child.stderr.on('data', (data) => {
    stderr = (stderr + data).slice(-1024)
  })
  const exited = new Promise<void>((resolve) => child.once('close', () => resolve()))
  const flight = new Promise<Flight>((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('Replay engine timed out')), 10000)
    const fail = (err: Error) => {
      clearTimeout(timer)
      reject(err)
    }
    child.on('error', fail)
    child.stdin.on('error', fail)
    child.once('close', () => fail(new Error(stderr || 'Replay engine stopped')))
    createInterface({ input: child.stdout }).once('line', (line) => {
      clearTimeout(timer)
      try {
        resolve(JSON.parse(line))
      } catch {
        reject(new Error('Invalid replay response'))
      }
    })
    child.stdin.write('load\n')
  })
  void flight.catch(() => child.kill())
  return {
    flight,
    pid: child.pid,
    async stop() {
      if (child.exitCode === null && !child.killed) child.stdin.end('quit\n')
      const timer = setTimeout(() => child.kill(), 1500)
      await exited
      clearTimeout(timer)
    },
  }
}
