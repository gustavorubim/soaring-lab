import { useEffect, useRef, useState } from 'react'
import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import type { Asset } from '../../shared/types'
import alps from './alps.png'
import { SoftwarePreview } from './software'
export type View = 'exterior' | 'cockpit' | 'side' | 'plan' | 'master'

async function loadMap(texture: Uint8Array) {
  const url = URL.createObjectURL(new Blob([new Uint8Array(texture)], { type: 'image/png' }))
  const map = await new T.TextureLoader().loadAsync(url).finally(() => URL.revokeObjectURL(url))
  map.anisotropy = 8
  return map
}

async function mesh({ obj, name, texture, finish }: Asset) {
  // Preserve nested OBJ8 engine-count visibility for the static hangar pose.
  const variants: Array<[number,number,number]> = []
  const hidden = [-1]
  const pos: number[] = [],
    normal: number[] = [],
    uv: number[] = [],
    indices: number[] = []
  for (const line of obj.split(/\r?\n/)) {
    if (name === 'cockpit' && line.startsWith('ANIM_begin')) hidden.push(hidden.at(-1)!)
    else if (name === 'cockpit' && line.startsWith('ANIM_end')) hidden.pop()
    else if (line.startsWith('ANIM_hide ') && line.endsWith('/acf_num_engines'))
      hidden[hidden.length-1] = Number(line.split(' ')[1])
    else if (line.startsWith('TRIS ') && hidden.at(-1)! >= 0) {
      const [,start,count] = line.split(' ').map(Number)
      variants.push([start,count,hidden.at(-1)!])
    } else if (line.startsWith('VT ')) {
      const [, x, y, z, nx, ny, nz, u, v] = line.split(/\s+/).map(Number)
      pos.push(x, y, z)
      normal.push(nx, ny, nz)
      uv.push(u, v)
    } else if (/^IDX(10)? /.test(line)) {
      indices.push(...line.trim().split(/\s+/).slice(1).map(Number))
    }
  }
  if (!pos.length || !indices.length || indices.length % 3) throw new Error('Malformed object: ' + name)
  for (let i = 0; i < indices.length; i += 3) [indices[i], indices[i + 2]] = [indices[i + 2], indices[i]]
  const geo = new T.BufferGeometry()
  geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3))
  geo.setAttribute('normal', new T.Float32BufferAttribute(normal, 3))
  geo.setAttribute('uv', new T.Float32BufferAttribute(uv, 2))
  geo.setIndex(indices)
  const map = await loadMap(texture)
  map.colorSpace = T.SRGBColorSpace
  const glass = name.includes('glass'),
    interior = name === 'cockpit'
  const mat = new T.MeshPhysicalMaterial({
    map: glass ? null : map,
    side: T.FrontSide,
    metalness: glass ? 0.46 : 0.015,
    roughness: glass ? 0.055 : interior ? 0.62 : 0.28,
    clearcoat: glass ? 1 : interior ? 0.08 : 0.52,
    clearcoatRoughness: 0.085,
    transparent: glass,
    depthWrite: !glass,
    opacity: glass ? 0.56 : 1,
    color: glass ? 0x517994 : 0xffffff,
    envMapIntensity: glass ? 2.1 : 0.46,
  })
  if (finish) {
    // OBJ8 stores tangent XY, metalness and gloss in RGBA. Read all four
    // channels from one linear texture and reconstruct the normal's Z.
    const packed = await loadMap(finish)
    mat.metalnessMap = mat.normalMap = packed
    mat.metalness = 1
    mat.clearcoat = 0
    mat.onBeforeCompile = (shader) => {
      shader.fragmentShader = '#define USE_PACKED_NORMALMAP\n' + shader.fragmentShader.replace(
        '#include <roughnessmap_fragment>',
        'float roughnessFactor = 1.0 - texture2D( normalMap, vNormalMapUv ).a;'
      )
    }
  }
  if (glass) map.dispose()
  const m = new T.Mesh(geo, mat)
  if (variants.length) {
    const index = geo.index!
    const original = index.array.slice()
    m.userData.variant = (res: boolean) => {
      for (const [start,count,hide] of variants) {
        if (hide === Number(res)) index.array.fill(0,start,start+count)
        else index.array.set(original.subarray(start,start+count),start)
      }
      index.needsUpdate = true
    }
  }
  m.name = name
  return m
}

export function Model({ view, reset, powered }: { view: View; reset: number; powered: boolean }) {
  const host = useRef<HTMLDivElement>(null)
  const [ready, setReady] = useState(false)
  const [error, setError] = useState('')
  const select = useRef<(v: View, res: boolean) => void>(() => {})
  useEffect(() => {
    const el = host.current!
    let gone = false
    const scene = new T.Scene()
    const camera = new T.PerspectiveCamera(31, 1, 0.015, 250)
    let renderer: T.WebGLRenderer | SoftwarePreview
    try {
      renderer = new URLSearchParams(location.search).get('preview') === 'software'
        ? new SoftwarePreview() : new T.WebGLRenderer({ antialias: true, alpha: true })
    } catch {
      renderer = new SoftwarePreview()
    }
    el.dataset.renderer = renderer instanceof SoftwarePreview ? 'software' : 'webgl'
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
    el.appendChild(renderer.domElement)
    const controls = new OrbitControls(camera, renderer.domElement)
    controls.enablePan = false
    const sun = new T.DirectionalLight(0xfff8e7, 1.84)
    sun.position.set(-6, 8, -3)
    scene.add(sun, new T.HemisphereLight(0xe8f4ff, 0xd3c8ba, 1.65))
    const draw = () => renderer.render(scene, camera)
    const disposeMesh = (m: Awaited<ReturnType<typeof mesh>>) => {
      m.geometry.dispose()
      m.material.map?.dispose()
      m.material.normalMap?.dispose()
      m.material.dispose()
    }
    let objects: Awaited<ReturnType<typeof mesh>>[] = []
    const env = new T.TextureLoader().load(alps, () => {
      if (!gone) draw()
    })
    env.mapping = T.EquirectangularReflectionMapping
    env.colorSpace = T.SRGBColorSpace
    scene.environment = env
    select.current = (v, res) => {
      const inside = v === 'cockpit' || v === 'master'
      controls.enableRotate = !inside
      controls.enableZoom = true
      controls.enablePan = inside
      controls.mouseButtons.LEFT = inside ? T.MOUSE.PAN : T.MOUSE.ROTATE
      controls.minDistance = inside ? 0.078 : 0.1
      controls.maxDistance = inside ? 0.70 : 100
      controls.target.set(0, 0.19, 2.8)
      camera.fov = 31
      if (v === 'exterior') {
        controls.target.set(-2.25, 0.19, 2.8)
        camera.position.set(-14.7, 4.5, -5.7)
      }
      if (v === 'side') camera.position.set(-7.8, 0.44, 3.43)
      if (v === 'plan') camera.position.set(0, Math.max(16, 38 / camera.aspect), 2.799)
      if (v === 'cockpit') {
        camera.position.set(0, 0.38, 1.54)
        controls.target.set(0, 0.2, 0.96)
        camera.fov = 45
      }
      if (v === 'master') {
        camera.position.set(-.071,.274,1.127)
        controls.target.set(-.156,.181,1.018)
        camera.fov = 24
      }
      objects.forEach((m) => {
        m.userData.variant?.(res)
        m.visible = (!inside || !m.name.includes('glass')) && (m.name !== 'res' || res)
      })
      camera.updateProjectionMatrix()
      controls.update()
      draw()
    }
    const resize = () => {
      camera.aspect = el.clientWidth / Math.max(el.clientHeight, 1)
      camera.updateProjectionMatrix()
      renderer.setSize(el.clientWidth, el.clientHeight)
      draw()
    }
    const obs = new ResizeObserver(resize)
    obs.observe(el)
    controls.addEventListener('change', draw)
    select.current('exterior', true)
    resize()
    window.lab
      .model()
      .then((files) => Promise.all(files.map(mesh)))
      .then((meshes) => {
        if (gone) {
          meshes.forEach(disposeMesh)
          return
        }
        objects = meshes
        scene.add(...objects)
        setReady(true)
      })
      .catch((err) => setError(String(err)))
    return () => {
      gone = true
      obs.disconnect()
      controls.dispose()
      env.dispose()
      objects.forEach(disposeMesh)
      renderer.dispose()
      renderer.domElement.remove()
    }
  }, [])
  useEffect(() => {
    select.current(view, powered)
  }, [view, reset, ready, powered])
  return (
    <div className="model" ref={host} data-rendered={ready} data-view={view}>
      {!ready && <span className="loading">{error || 'Loading aircraft…'}</span>}
    </div>
  )
}
