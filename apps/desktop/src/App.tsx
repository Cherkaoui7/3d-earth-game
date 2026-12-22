import { Suspense, useEffect, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { PerspectiveCamera, useGLTF } from '@react-three/drei'
import * as THREE from 'three'

const PLAYER_SPEED = 60
const SPRINT_SPEED = 200
const PLAYER_HEIGHT = 1.7

// Terrain bounds from the generated GLB.
const TERRAIN_BOUNDS = {
  minX: -16048.3,
  maxX: 14281.7,
  minZ: -15677.94,
  maxZ: 16812.06,
}

const START_POSITION = {
  x: -867,
  z: 586,
  y: 150,
}

function PlayerControls() {
  const { camera, gl } = useThree()

  const keys = useRef<Record<string, boolean>>({})
  const yaw = useRef(0)
  const pitch = useRef(-0.25)

  useEffect(() => {
    camera.position.set(
      START_POSITION.x,
      START_POSITION.y + PLAYER_HEIGHT,
      START_POSITION.z
    )

    camera.rotation.order = 'YXZ'
    camera.rotation.set(pitch.current, yaw.current, 0, 'YXZ')

    const handleKeyDown = (event: KeyboardEvent) => {
      const key = event.key.toLowerCase()

      if (['w', 'q', 's', 'd', ' '].includes(key)) {
        event.preventDefault()
      }

      keys.current[key] = true
    }

    const handleKeyUp = (event: KeyboardEvent) => {
      keys.current[event.key.toLowerCase()] = false
    }

    const handleMouseMove = (event: MouseEvent) => {
      if (document.pointerLockElement !== gl.domElement) return

      const sensitivity = 0.002

      yaw.current -= event.movementX * sensitivity
      pitch.current -= event.movementY * sensitivity

      pitch.current = THREE.MathUtils.clamp(
        pitch.current,
        -Math.PI / 2.1,
        Math.PI / 2.1
      )

      camera.rotation.set(pitch.current, yaw.current, 0, 'YXZ')
    }

    const handleVisibilityChange = () => {
      if (document.hidden) {
        keys.current = {}
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    window.addEventListener('keyup', handleKeyUp)
    window.addEventListener('mousemove', handleMouseMove)

    document.addEventListener(
      'visibilitychange',
      handleVisibilityChange
    )

    return () => {
      window.removeEventListener('keydown', handleKeyDown)
      window.removeEventListener('keyup', handleKeyUp)
      window.removeEventListener('mousemove', handleMouseMove)

      document.removeEventListener(
        'visibilitychange',
        handleVisibilityChange
      )
    }
  }, [camera, gl])

  useFrame((_, delta) => {
    const movement = new THREE.Vector3()

    const forward = new THREE.Vector3(
      -Math.sin(yaw.current),
      0,
      -Math.cos(yaw.current)
    )

    const right = new THREE.Vector3(
      Math.cos(yaw.current),
      0,
      Math.sin(yaw.current)
    )

    if (keys.current.w) movement.add(forward)
    if (keys.current.s) movement.sub(forward)
    if (keys.current.d) movement.add(right)
    if (keys.current.q) movement.sub(right)

    if (movement.lengthSq() > 0) {
      const speed = keys.current.shift ? SPRINT_SPEED : PLAYER_SPEED
      movement.normalize()
      movement.multiplyScalar(
        speed * Math.min(delta, 0.05)
      )

      camera.position.add(movement)
    }

    camera.position.x = THREE.MathUtils.clamp(
      camera.position.x,
      TERRAIN_BOUNDS.minX,
      TERRAIN_BOUNDS.maxX
    )

    camera.position.z = THREE.MathUtils.clamp(
      camera.position.z,
      TERRAIN_BOUNDS.minZ,
      TERRAIN_BOUNDS.maxZ
    )

    // Temporary fixed elevation until terrain collision is implemented.
    camera.position.y = START_POSITION.y + PLAYER_HEIGHT
  })

  return null
}

function Terrain() {
  const { scene } = useGLTF('/terrain/rabat-sale_terrain.glb')

  useEffect(() => {
    scene.traverse((child) => {
      if (child instanceof THREE.Mesh) {
        child.material = new THREE.MeshStandardMaterial({
          color: '#6b7d5c',
          roughness: 0.9,
          metalness: 0.05,
          side: THREE.DoubleSide,
        })
      }
    })
  }, [scene])

  return (
    <primitive
      object={scene}
      dispose={null}
    />
  )
}

useGLTF.preload('/terrain/rabat-sale_terrain.glb')

function World() {
  return (
    <>
      <color attach="background" args={['#91a9b9']} />

      <ambientLight intensity={0.8} />

      <directionalLight
        position={[300, 500, 200]}
        intensity={2}
      />

      <Suspense fallback={null}>
        <Terrain />
      </Suspense>

      <axesHelper args={[10]} />
    </>
  )
}

function App() {
  const [isPlaying, setIsPlaying] = useState(false)

  useEffect(() => {
    const handlePointerLockChange = () => {
      setIsPlaying(
        document.pointerLockElement !== null
      )
    }

    document.addEventListener(
      'pointerlockchange',
      handlePointerLockChange
    )

    return () => {
      document.removeEventListener(
        'pointerlockchange',
        handlePointerLockChange
      )
    }
  }, [])

  const startGame = (
    event: React.MouseEvent<HTMLButtonElement>
  ) => {
    event.currentTarget.blur()

    const canvas = document.querySelector('canvas')
    canvas?.requestPointerLock()
  }

  return (
    <main className="game">
      <Canvas
        dpr={[1, 1.5]}
        gl={{
          antialias: false,
          powerPreference: 'high-performance',
        }}
      >
        <PerspectiveCamera
          makeDefault
          fov={75}
          near={0.1}
          far={40000}
        />

        <PlayerControls />
        <World />
      </Canvas>

      <div className="game-ui">
        <div className="top-bar">
          <span>RABAT – SALÉ 2026</span>
          <span>DEVELOPMENT BUILD</span>
        </div>

        {isPlaying && (
          <div className="crosshair">+</div>
        )}

        {!isPlaying && (
          <div className="instructions">
            <h1>RABAT – SALÉ</h1>
            <p>Real terrain prototype</p>

            <button onClick={startGame}>
              ENTER WORLD
            </button>

            <div className="controls-info">
              <span>W Q S D — MOVE</span>
              <span>MOUSE — LOOK</span>
              <span>ESC — RELEASE MOUSE</span>
            </div>
          </div>
        )}

        <div className="bottom-bar">
          <span>WORLD: RABAT–SALÉ TERRAIN</span>
          <span>ENGINE: THREE.JS</span>
        </div>
      </div>
    </main>
  )
}

export default App