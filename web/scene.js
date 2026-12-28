// A sea of markets. Every buoy is one market; markets that move together float near each other. A real price move lifts a
// buoy or pulls it under. The rings are drawn from each jump for the eye; the buoys' heights are the data.
(function (root) {
  const T = THREE,
    C = { sky: 0xe4eeee, still: 0xfffaf0, up: 0xe2431e, down: 0x14235c, line: 0x0b2f3f },
    MAXR = 28,
    lift = (c) => 5.4 * Math.tanh(c / 34); // cents to height
  const VERT = `
    uniform float time; uniform vec4 rip[${MAXR}]; varying vec3 P; varying vec3 N; varying float H;
    float h(vec2 p){
      float y = .05*sin(p.x*.9+time*.8)+.04*sin(p.y*1.3-time*.6+p.x*.4);
      for(int i=0;i<${MAXR};i++){ float a=rip[i].w; if(a==0.) continue;
        float r=distance(p,rip[i].xy), f=r-rip[i].z*4.2, e=exp(-f*f*.9)*exp(-rip[i].z*.42);
        y+=a*e*cos(f*2.6); }
      return y; }
    void main(){ vec3 q=position; float e=.12; vec2 p=vec2(q.x,q.z);
      H=h(p); q.y=H; N=normalize(vec3(H-h(p+vec2(e,0.)),e,H-h(p+vec2(0.,e)))); P=q;
      gl_Position=projectionMatrix*modelViewMatrix*vec4(q,1.); }`,
    FRAG = `
    uniform vec3 sky; varying vec3 P; varying vec3 N; varying float H;
    void main(){ vec3 v=normalize(cameraPosition-P); float fr=pow(1.-max(dot(v,N),0.),3.);
      vec3 deep=vec3(.075,.42,.50), light=vec3(.42,.74,.74);
      float sun=max(dot(N,normalize(vec3(-.45,.75,.35))),0.);
      vec3 c=mix(deep,light,smoothstep(.55,1.02,sun)*.55+fr*.5);
      c+=vec3(1.)*smoothstep(.16,.42,H)*.42;
      c+=vec3(1.)*pow(max(dot(reflect(-v,N),normalize(vec3(-.5,.62,-.5))),0.),60.)*.35;
      float d=length(P.xz); float edge=smoothstep(19.,34.,d);
      gl_FragColor=vec4(mix(c,sky,edge),mix(.66,1.,edge)); }`;
  class Sea {
    constructor(canvas, nodes) {
      this.nodes = nodes;
      const n = (this.n = nodes.length);
      this.r = new T.WebGLRenderer({ canvas, antialias: true });
      this.r.setPixelRatio(Math.min(2, devicePixelRatio || 1));
      const s = (this.s = new T.Scene());
      s.background = new T.Color(C.sky);
      this.cam = new T.PerspectiveCamera(32, 1, 0.1, 200);
      s.add(new T.HemisphereLight(0xffffff, 0x9fc4c4, 2.1));
      const sun = new T.DirectionalLight(0xfff1d6, 1.9);
      sun.position.set(-9, 15, 7);
      s.add(sun);
      // the shader writes the sky colour straight to the screen, so it is not converted
      this.u = { time: { value: 0 }, rip: { value: new Float32Array(MAXR * 4) }, sky: { value: new T.Color().setRGB(((C.sky >> 16) & 255) / 255, ((C.sky >> 8) & 255) / 255, (C.sky & 255) / 255) } };
      const g = new T.PlaneGeometry(76, 76, 280, 280);
      g.rotateX(-Math.PI / 2);
      this.water = new T.Mesh(g, new T.ShaderMaterial({ uniforms: this.u, vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false }));
      this.water.renderOrder = 2;
      s.add(this.water);
      const mat = () => new T.MeshStandardMaterial({ roughness: 0.45 });
      const body = new T.SphereGeometry(1, 16, 12);
      body.scale(1, 0.86, 1);
      this.body = new T.InstancedMesh(body, mat(), n);
      this.mast = new T.InstancedMesh(new T.CylinderGeometry(1, 1, 1, 6, 1, true), mat(), n);
      this.body.frustumCulled = this.mast.frustumCulled = false;
      s.add(this.body, this.mast);
      this.web = new T.LineSegments(new T.BufferGeometry(), new T.LineBasicMaterial({ color: C.line, transparent: true, opacity: 0.75 }));
      this.web.frustumCulled = false;
      this.web.renderOrder = 3;
      s.add(this.web);
      this.h = new Float32Array(n);
      this.want = new Float32Array(n);
      this.show = new Float32Array(n); // 0 hidden, 1 trading
      this.size = new Float32Array(n);
      this.pop = new Float32Array(n);
      this.lit = null;
      this.rings = [];
      this.o = new T.Object3D();
      this.c = new T.Color();
      for (const k of ["still", "up", "down"]) this[k] = new T.Color(C[k]);
      this.v = new T.Vector3();
      this.yaw = 0;
      this.pitch = 0.62;
      this.dist = 47;
      this.drag(canvas);
      this.resize();
    }
    drag(el) {
      let p = null;
      el.addEventListener("pointerdown", (e) => {
        p = [e.clientX, e.clientY];
        this.moved = 0;
        el.setPointerCapture(e.pointerId);
      });
      el.addEventListener("pointermove", (e) => {
        if (!p) return;
        this.moved += Math.abs(e.clientX - p[0]) + Math.abs(e.clientY - p[1]);
        this.yaw -= (e.clientX - p[0]) * 0.005;
        if (e.pointerType === "mouse") this.pitch = Math.max(0.12, Math.min(1.5, this.pitch + (e.clientY - p[1]) * 0.004));
        p = [e.clientX, e.clientY];
      });
      for (const k of ["pointerup", "pointercancel"]) el.addEventListener(k, () => (p = null));
      el.addEventListener("wheel", (e) => {
        if (!e.ctrlKey && !e.metaKey) return;
        e.preventDefault();
        this.dist = Math.max(14, Math.min(80, this.dist * Math.exp(e.deltaY * 0.002)));
      }, { passive: false });
    }
    resize() {
      const c = this.r.domElement;
      this.r.setSize(c.clientWidth, c.clientHeight, false);
      this.cam.aspect = this.wide = c.clientWidth / c.clientHeight;
      const w = c.clientWidth, h = c.clientHeight;
      if (w > 1000) this.cam.setViewOffset(w, h, 150, 0, w, h); // the list covers the right side, so the sea is centred beside it
      else this.cam.setViewOffset(w, h, 0, w < 760 ? 75 : 0, w, h);
      this.cam.updateProjectionMatrix();
    }
    ring(k, cents) {
      const q = this.nodes[k];
      this.rings.push({ x: q[2], z: q[3], t: 0, a: Math.min(0.62, 0.1 + Math.abs(cents) * 0.022) * (cents < 0 ? -1 : 1) });
      if (this.rings.length > MAXR) this.rings.shift();
      this.pop[k] = 1;
    }
    links(pairs, tall) {
      const a = new Float32Array(pairs.length * 6);
      pairs.forEach(([i, j], k) => {
        const p = this.nodes[i], q = this.nodes[j];
        a.set([p[2], tall ? this.h[i] + p[4] * 0.35 : 0.35, p[3], q[2], tall ? this.h[j] + q[4] * 0.35 : 0.35, q[3]], k * 6);
      });
      this.web.geometry.dispose();
      this.web.geometry = new T.BufferGeometry();
      this.web.geometry.setAttribute("position", new T.BufferAttribute(a, 3));
    }
    jump() {
      this.h.set(this.want);
      this.size.set(this.show);
    }
    draw(dt) {
      this.u.time.value += dt;
      const k = 1 - Math.exp(-dt * 6), { o, c } = this;
      this.rings = this.rings.filter((r) => (r.t += dt) < 9);
      this.u.rip.value.fill(0);
      this.rings.forEach((r, i) => this.u.rip.value.set([r.x, r.z, r.t, r.a], i * 4));
      const t = this.u.time.value;
      for (let i = 0; i < this.n; i++) {
        const q = this.nodes[i], h = (this.h[i] += (this.want[i] - this.h[i]) * k), s = (this.size[i] += (this.show[i] - this.size[i]) * k);
        this.pop[i] *= Math.exp(-dt * 2.2);
        const r = Math.max(0.0001, q[4] * (0.82 + 0.5 * Math.min(1, Math.abs(h) / 1.6) + 0.7 * this.pop[i]) * s), bob = Math.abs(h) < 0.15 ? 0.05 * Math.sin(t * 1.4 + i) : 0;
        o.position.set(q[2], h + bob + r * 0.35, q[3]);
        o.scale.setScalar(r);
        o.updateMatrix();
        this.body.setMatrixAt(i, o.matrix);
        const m = Math.min(1, Math.abs(h) / 0.75);
        c.copy(this.still).lerp(h > 0 ? this.up : this.down, m);
        if (this.lit && !this.lit.has(i)) c.lerp(Sea.pale, 0.72);
        this.body.setColorAt(i, c);
        o.position.set(q[2], h / 2, q[3]);
        const w = Math.max(0.0001, 0.035 * s);
        o.scale.set(w, Math.max(0.001, Math.abs(h)), w);
        o.updateMatrix();
        this.mast.setMatrixAt(i, o.matrix);
        this.mast.setColorAt(i, c);
      }
      for (const m of [this.body, this.mast]) (m.instanceMatrix.needsUpdate = true), (m.instanceColor.needsUpdate = true);
      const d = this.dist * Math.max(1, 1.42 / this.wide) * (this.wide < 1 ? 0.8 : 1);
      this.cam.position.set(d * Math.sin(this.yaw) * Math.cos(this.pitch), d * Math.sin(this.pitch), d * Math.cos(this.yaw) * Math.cos(this.pitch));
      this.cam.lookAt(0, 0, this.wide < 1 ? 0 : 0.8);
      this.r.render(this.s, this.cam);
    }
    screen(x, y, z) {
      const v = this.v.set(x, y, z).project(this.cam), c = this.r.domElement;
      return [((v.x + 1) / 2) * c.clientWidth, ((1 - v.y) / 2) * c.clientHeight];
    }
    pick(x, y) {
      let best = -1, d = 22;
      for (let i = 0; i < this.n; i++) {
        if (this.show[i] < 0.5) continue;
        const q = this.nodes[i], [a, b] = this.screen(q[2], this.h[i], q[3]), e = Math.hypot(a - x, b - y);
        if (e < d) (d = e), (best = i);
      }
      return best;
    }
  }
  Sea.pale = new T.Color(0x8fbabd);
  Sea.lift = lift;
  root.Sea = Sea;
})(window);
