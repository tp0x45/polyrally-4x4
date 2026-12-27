"""Selective mountain stage revisions; original vehicle dynamics are untouched."""
from world_integrity import MOUNTAIN_STAGES


def refine_mountain(stage):
    key=stage['id']
    if key not in ('mountain','lovcen','moraca'):return
    from world import _generate_tv_cameras
    stage['mountain_corridor']=True; stage['route_revision']='0118'
    road=stage['roads'][0]; pts=road['points']; sc=stage['scenery']; route=stage['routes'][0]
    if key=='mountain':
        # A low, gravel-coloured constructed crest; the common ramp contact
        # code is unchanged. Clear paved approach and landing before snow.
        for i,p in enumerate(pts):
            if i<20:road['seg_surfaces'][i]='rain'
        stage['ramps']=[dict(x=0.,z_start=55.,z_end=79.,width=10.2,height=.85,y_base=0.,yaw=0.,material='gravel')]
        stage['pacenotes']=[(pts[2],'CLEARED ROAD / LOW CREST JUMP',(255,216,120)),(pts[20],'SNOW CLIMB / LOW GRIP',(160,225,255)),(pts[54],'HAIRPIN RIGHT / BRAKE EARLY',(255,145,90)),(pts[85],'OPEN PASS / DESCENT',(255,190,100)),(pts[123],'VILLAGE / TIGHT LEFT',(255,210,100)),(pts[170],'SNOW CREST / BRAKE',(160,225,255)),(pts[197],'SEDLO / FINAL CLIMB',(160,240,180))]
        stage['tv_cams']=_generate_tv_cameras(pts,22)
        # Reuse the existing scenery, thinning forest only on the open summit.
        route['medals']=(80.,110.,150.)
    elif key=='lovcen':
        stage['title']='LOVCEN HILL CLIMB II'; road['name']='Lovcen Hill Climb II'; road['width']=9.6
        route.update(name='Lovcen Hill Climb II',medals=(78.,105.,140.))
        # Keep asphalt throughout; the mid-stage dip introduces a short
        # speed-building section before the final series of switchbacks.
        stage['pacenotes']=[(pts[12],'VILLAGE / HAIRPIN AHEAD',(255,210,100)),(pts[45],'STONE BENDS / BRAKE EARLY',(255,180,95)),(pts[77],'RIDGE / SHORT DESCENT',(160,225,240)),(pts[104],'SWITCHBACKS / CONTROL SPEED',(255,190,100)),(pts[145],'SUMMIT ROAD / ACCELERATE',(160,240,180))]
        stage['tv_cams']=_generate_tv_cameras(pts,18)
        # Landmarks are placed well outside the roadway; the global clearance
        # audit still validates their entire footprint against all switchbacks.
        sc.append(dict(type='villa',x=270.,z=268.,y=0.,w=12.,d=8.,h=5.))
        sc.append(dict(type='rock',x=560.,z=205.,y=0.,r=3.,h=4.))
    else:
        # Preserve the complete bridge and tunnel approaches, deck and gates.
        # New grip sectors are away from the structures, avoiding a geometry
        # change around the canal and tunnel portal collision models.
        stage['title']='MORACA CANYON RALLY II'; route['name']='Moraca Canyon / Mountain Pass II'
        for i in range(len(pts)):
            if 48<=i<69:road['seg_surfaces'][i]='rain'
            elif 199<=i<217:road['seg_surfaces'][i]='gravel'
        stage['pacenotes'] += [(pts[42],'WET CANYON CLIMB / LOW GRIP',(160,225,255)),(pts[194],'GRAVEL RIDGE AHEAD',(255,210,100)),(pts[218],'ASPHALT DESCENT',(255,190,100))]
        route['medals']=(130.,170.,215.)
