// Display-only adapters. Tracking, local mapping and loop closing remain upstream.
#include "MapDrawer.h"
#include "Viewer.h"
#include <stdexcept>
namespace ORB_SLAM3 {
MapDrawer::MapDrawer(Atlas* atlas, const std::string&, Settings*) : mpAtlas(atlas) {}
void MapDrawer::SetCurrentCameraPose(const Sophus::SE3f& Tcw) {
    std::unique_lock<std::mutex> lock(mMutexCamera);
    mCameraPose = Tcw.inverse();
}
Viewer::Viewer(System*, FrameDrawer*, MapDrawer*, Tracking*, const std::string&, Settings*) {
    throw std::runtime_error("This build requires bUseViewer=false");
}
void Viewer::Run() { throw std::runtime_error("Pangolin viewer disabled"); }
void Viewer::RequestStop() {}
bool Viewer::isStopped() { return true; }
void Viewer::Release() {}
void Viewer::RequestFinish() {}
bool Viewer::isFinished() { return true; }
}
