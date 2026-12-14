import * as T from './three.module.js'
const loader=new T.GLTFLoader()
document.querySelectorAll('#assets canvas').forEach((canvas,i)=>{
  const asset=window.production.assets[i]
  const binary=Uint8Array.from(atob(asset.data),c=>c.charCodeAt(0))
  loader.parse(binary.buffer,'',({scene:model})=>{
    const scene=new T.Scene(), camera=new T.PerspectiveCamera(32,1,.01,100)
    const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true})
    renderer.setPixelRatio(Math.min(devicePixelRatio,2))
    const sun=new T.DirectionalLight(0xffeedd,2.3)
    sun.position.set(-3,6,4)
    const rim=new T.DirectionalLight(0xc9e9ff,3)
    rim.position.set(2,4,-3)
    const pivot=new T.Group()
    scene.add(pivot,new T.HemisphereLight(0xffffff,0x8492ae,1.9),sun,rim)
    const box=new T.Box3().setFromObject(model)
    model.position.sub(box.getCenter(new T.Vector3()))
    pivot.add(model)
    pivot.rotation.y=-.42
    const radius=box.getSize(new T.Vector3()).length()/2
    function render(){renderer.render(scene,camera)}
    new ResizeObserver(()=>{
      const w=canvas.clientWidth,h=canvas.clientHeight
      renderer.setSize(w,h,false)
      camera.aspect=w/h
      camera.position.set(0,.29,1).setLength(radius*3.95/Math.min(camera.aspect,1))
      camera.lookAt(0,0,0)
      camera.updateProjectionMatrix()
      render()
    }).observe(canvas)
    let x
    canvas.onpointerdown=e=>{x=e.clientX;canvas.setPointerCapture(e.pointerId)}
    canvas.onpointermove=e=>{
      if(!canvas.hasPointerCapture(e.pointerId))return
      pivot.rotation.y+=(e.clientX-x)/80
      x=e.clientX
      render()
    }
    canvas.onkeydown=e=>{
      if(!['ArrowLeft','ArrowRight'].includes(e.key))return
      e.preventDefault()
      pivot.rotation.y+=e.key==='ArrowRight'?.25:-.25
      render()
    }
    canvas.dataset.loaded='true'
  })
})

