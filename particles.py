"""Deterministic, replay-aware dust/snow/mud samples. No per-frame particle state."""
import math

def spray_samples(frame,idx,age):
    x,y,z,yaw=frame[:4]; surface=frame[12]
    if surface not in ('snow','mud','gravel','water') or abs(frame[8])<(1.0 if surface=='water' else 5): return ()
    # Two wheel tracks, widening as the particles age; not a string of spheres.
    out=[]
    for j in (-1,1):
        phase=idx*1.731+j*2.71
        spread=j*(.70+age*.9)+math.sin(phase)*(.16+.38*age)
        back=-.85-age*.6+math.cos(phase*1.3)*.25
        lift=.16+(math.sin(phase*2.1)*.5+.5)*(.22+age*.42)
        out.append((x+math.cos(yaw)*spread+math.sin(yaw)*back,y+lift+(.65 if surface=='water' else 0.),z-math.sin(yaw)*spread+math.cos(yaw)*back, max(0.,1-age/1.1)))
    return out

def make_sprites(pygame):
    # Cache all sizes/opacity levels once, after display initialization.
    out={}
    for name,color in [('snow',(217,232,239)),('gravel',(180,158,121)),('mud',(119,88,62)),('water',(188,224,230)),('smoke',(158,161,160))]:
        for size in (3,5,7,9,12):
            for opacity in (1,2,3):
                surf=pygame.Surface((size,size),pygame.SRCALPHA); mid=(size-1)/2
                for y in range(size):
                    for x in range(size):
                        r=math.hypot(x-mid,(y-mid)*1.15)/max(1.,size/2)
                        alpha=int(max(0.,1-r)**1.3*opacity*36)
                        surf.set_at((x,y),(*color,alpha))
                out[name,size,opacity]=surf.convert_alpha()
    return out
