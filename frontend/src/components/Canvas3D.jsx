import React, { useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Float, Sphere, MeshDistortMaterial, OrbitControls } from '@react-three/drei';

function AICoreSphere() {
  const meshRef = useRef();
  const ringRef1 = useRef();
  const ringRef2 = useRef();

  useFrame((state, delta) => {
    if (meshRef.current) {
      meshRef.current.rotation.y += delta * 0.4;
      meshRef.current.rotation.x += delta * 0.2;
    }
    if (ringRef1.current) {
      ringRef1.current.rotation.x += delta * 0.5;
      ringRef1.current.rotation.z += delta * 0.3;
    }
    if (ringRef2.current) {
      ringRef2.current.rotation.y += delta * 0.6;
      ringRef2.current.rotation.x -= delta * 0.2;
    }
  });

  return (
    <group>
      {/* Central Pulsing AI Core */}
      <Float speed={2.5} rotationIntensity={0.8} floatIntensity={1.2}>
        <Sphere ref={meshRef} args={[1.3, 64, 64]}>
          <MeshDistortMaterial
            color="#7c3aed"
            emissive="#4338ca"
            emissiveIntensity={0.6}
            roughness={0.15}
            metalness={0.8}
            distort={0.35}
            speed={2.2}
          />
        </Sphere>
      </Float>

      {/* Orbiting Tech Rings */}
      <mesh ref={ringRef1} rotation={[Math.PI / 4, 0, 0]}>
        <torusGeometry args={[2.2, 0.025, 16, 100]} />
        <meshStandardMaterial color="#38bdf8" emissive="#0284c7" emissiveIntensity={0.8} />
      </mesh>

      <mesh ref={ringRef2} rotation={[-Math.PI / 3, Math.PI / 6, 0]}>
        <torusGeometry args={[2.5, 0.02, 16, 100]} />
        <meshStandardMaterial color="#a855f7" emissive="#7e22ce" emissiveIntensity={0.9} />
      </mesh>

      {/* Data particle satellites */}
      {[0, 1, 2, 3, 4, 5].map((i) => {
        const angle = (i / 6) * Math.PI * 2;
        const radius = 2.0;
        return (
          <mesh
            key={i}
            position={[Math.cos(angle) * radius, Math.sin(angle) * 0.8, Math.sin(angle) * radius]}
          >
            <sphereGeometry args={[0.07, 16, 16]} />
            <meshStandardMaterial color="#67e8f9" emissive="#38bdf8" emissiveIntensity={1.2} />
          </mesh>
        );
      })}
    </group>
  );
}

export default function Canvas3D() {
  return (
    <div className="w-full h-full min-h-[350px] lg:min-h-[460px] relative">
      <Canvas
        camera={{ position: [0, 0, 5.5], fov: 45 }}
        className="cursor-grab active:cursor-grabbing"
      >
        <ambientLight intensity={0.7} />
        <directionalLight position={[10, 10, 5]} intensity={1.5} color="#c084fc" />
        <pointLight position={[-10, -10, -5]} intensity={1} color="#38bdf8" />
        <AICoreSphere />
        <OrbitControls enableZoom={false} enablePan={false} autoRotate autoRotateSpeed={0.8} />
      </Canvas>
    </div>
  );
}
