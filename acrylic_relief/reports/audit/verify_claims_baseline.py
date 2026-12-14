"""Kiểm chứng các nhận định của reviewer trên code baseline (tag baseline-v0.1)."""
import math, json
import numpy as np, fcl, trimesh
from acrylic_relief.geometry import Plane, fit_plane
from acrylic_relief.config import Config
from acrylic_relief.pins import PinLibrary
from acrylic_relief.placement import solve_seats
R = {}
# P0.1 planarity
xy = np.array([[0,0],[20,0],[20,20],[0,20]],float); z = np.array([10,10,12,10.])
pl,res = fit_plane(xy,z,10,10)
manuf = pl.lift(xy)
R["P0.1"] = {"fit_plane":[pl.zc-0.05*10-0.05*10, pl.gx, pl.gy], "artistic_residuals": list(np.round(z-manuf[:,2],3)),
  "manufacturing_vertices_coplanar_residual": float(np.max(np.abs(manuf[:,2]-pl.z(xy[:,0],xy[:,1])))),
  "verdict":"Reviewer đúng về dữ liệu nghệ thuật, nhưng hình học sản xuất baseline đã luôn phẳng (đỉnh 3D được sinh bằng plane.lift). Thiếu: báo cáo sai lệch thẩm mỹ theo từng mảnh."}
cfg=Config(); lib=PinLibrary(cfg.pins)
# P0.3 tolerance stack
pin_tol, hole_tol = 0.15, 0.10
worst=[]
for j in range(len(cfg.pins.tier_diams)-1):
    Dp=cfg.pins.tier_diams[j+1]; hole=Dp+2*cfg.pins.hole_clearance
    worst.append(round(((hole-hole_tol)-(Dp+pin_tol))/2,4))
R["P0.3"]={"min_radial_clearance_worst_case_per_tier":worst,"verdict":"Reviewer đúng: âm ở mọi tầng (-0.025 mm)."}
# P0.5 engagement
Rs,Rp,th=3.3,2.9,math.radians(25)
R["P0.5"]={"delta_z_uphill":round((Rs+Rp)*math.tan(th),3),"tip_len":cfg.pins.tip_len,
  "verdict":"Reviewer đúng: phía dốc lên mặt dưới mica cao hơn đỉnh đầu chốt ⇒ không có định vị chống trượt xuống dốc."}
# P0.6 fillet
R["P0.6"]={"nominal_bearing":round((cfg.pins.tier_diams[0]-cfg.pins.tier_diams[1])/2-cfg.pins.hole_clearance,3),
  "usable_with_fillet_0.15":round((cfg.pins.tier_diams[0]-cfg.pins.tier_diams[1])/2-cfg.pins.hole_clearance-0.15,3),"verdict":"Đúng."}
# P0.8 stress
F=5.7*9.81e-3
R["P0.8"]={"reviewer_3pins_d3.6_L30":round(32*F/3*30/(math.pi*3.6**3),4),"reviewer_1pin":round(32*F*30/(math.pi*3.6**3),4),
  "baseline_formula_d6.6_L20":round(32*F/3*20/(math.pi*6.6**3),4),
  "verdict":"Công thức/đơn vị baseline đúng nhưng dùng tiết diện thân Ø6.6 thay vì tiết diện yếu nhất (chân xẻ rãnh, tầng nhỏ), không xét tải dồn 1 chốt, không Kt ⇒ đánh giá thấp."}
# P0.9 containment
def obj(m):
    b=fcl.BVHModel(); b.beginModel(len(m.vertices),len(m.faces)); b.addSubModel(m.vertices,m.faces); b.endModel(); return fcl.CollisionObject(b,fcl.Transform())
A=trimesh.creation.box((10,10,10)); B=trimesh.creation.box((2,2,2))
res=fcl.CollisionResult(); fcl.collide(obj(A),obj(B),fcl.CollisionRequest(),res)
dres=fcl.DistanceResult(); d=fcl.distance(obj(A),obj(B),fcl.DistanceRequest(),dres)
R["P0.9"]={"fcl_is_collision":bool(res.is_collision),"fcl_distance":d,"verdict":"Reviewer đúng: FCL BVH mesh-mesh bỏ sót khối nằm trong khối. Ngoài ra baseline dùng đa giác NGOẠI tiếp cho lỗ (lỗ to hơn) ⇒ không bảo thủ."}
# P1.2 snap search
poly=np.array([[0,0],[40,0],[40,12],[0,12]],float)
art=Plane(20,6,16,0,math.tan(math.radians(24)))
pins=[np.array([8.,1.5]),np.array([32.,1.5]),np.array([20.,10.5])]
c2=Config(); c2.tilt_max_deg=25
pl3,seats3,info3=solve_seats(poly,art,pins,c2,PinLibrary(c2.pins),k=3)
pl9,seats9,info9=solve_seats(poly,art,pins,c2,PinLibrary(c2.pins),k=30)
R["P1.2"]={"k3":{"violation":info3["violation"],"tilt":round(math.degrees(pl3.tilt),2)},"k30":{"violation":info9["violation"],"tilt":round(math.degrees(pl9.tilt),2)},
  "verdict":"So sánh tìm kiếm hẹp vs rộng trên mảnh dốc gần giới hạn."}
json.dump(R,open("reports/audit/verify_claims_baseline.json","w"),indent=1,ensure_ascii=False)
for k,v in R.items(): print(k,{a:b for a,b in v.items() if a!='verdict'})
