#include "System.h"
#include "Atlas.h"
#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>
#include <chrono>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <filesystem>
#include <thread>

int main(int argc, char** argv) {
    if (argc != 5) {
        std::cerr << "Usage: run_pubg vocabulary settings manifest output_dir\n";
        return 2;
    }
    cv::setNumThreads(2);
    const std::filesystem::path out(argv[4]);
    std::filesystem::create_directories(out / "snapshots");
    ORB_SLAM3::System slam(argv[1], argv[2], ORB_SLAM3::System::MONOCULAR, false);
    std::ifstream manifest(argv[3]);
    std::ofstream log(out / "tracking.csv");
    std::ofstream features(out / "features.jsonl");
    log << "frame,time_s,state,map_id,keypoints,mapped_points,track_ms,x,y,z,qx,qy,qz,qw\n";
    log << std::setprecision(9);
    double t; std::string path; int n=0, ok=0;
    const auto start=std::chrono::steady_clock::now();
    while (manifest >> t >> std::quoted(path)) {
        cv::Mat im=cv::imread(path, cv::IMREAD_COLOR);
        if (im.empty()) { std::cerr << "Cannot read " << path << '\n'; return 3; }
        const auto t0=std::chrono::steady_clock::now();
        auto Tcw=slam.TrackMonocular(im,t);
        const double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t0).count();
        const int state=slam.GetTrackingState();
        const auto kp=slam.GetTrackedKeyPointsUn();
        const auto mp=slam.GetTrackedMapPoints();
        int matched=0;
        for(auto* p:mp) if(p) ++matched;
        const auto mapid=slam.GetAtlasForDiagnostics()->GetCurrentMap()->GetId();
        log << n << ',' << t << ',' << state << ',' << mapid << ',' << kp.size() << ',' << matched << ',' << ms;
        if(state==2) {
            ++ok;
            const auto Twc=Tcw.inverse();
            const auto p=Twc.translation(); const auto q=Twc.unit_quaternion();
            log << ',' << p.x() << ',' << p.y() << ',' << p.z() << ',' << q.x() << ',' << q.y() << ',' << q.z() << ',' << q.w();
        } else { log << ",nan,nan,nan,nan,nan,nan,nan"; }
        log << '\n'; log.flush();
        features << '[';
        bool first=true;
        if(state==2) for(size_t i=0;i<kp.size() && i<mp.size();++i) if(mp[i]) {
            if(!first) features << ',';
            features << '[' << kp[i].pt.x << ',' << kp[i].pt.y << ']'; first=false;
        }
        features << "]\n";
        if(n%20==0) {
            for(size_t i=0;i<kp.size();++i) if(i<mp.size() && mp[i]) cv::circle(im,kp[i].pt,2,cv::Scalar(0,255,0),1);
            cv::putText(im,"ORB-SLAM3 state="+std::to_string(state)+" map="+std::to_string(mapid),{15,25},cv::FONT_HERSHEY_SIMPLEX,0.6,{0,255,255},2);
            cv::imwrite((out/"snapshots"/("frame_"+std::to_string(n)+".jpg")).string(),im);
            std::cout << "PROGRESS frame=" << n << " time=" << t << " state=" << state << " matched=" << matched << std::endl;
        }
        ++n;
        std::this_thread::sleep_until(start+std::chrono::duration_cast<std::chrono::steady_clock::duration>(std::chrono::duration<double>(t)));
    }
    slam.Shutdown();
    for(int attempt=0;attempt<500 && !slam.WorkersFinishedForDiagnostics();++attempt)
        std::this_thread::sleep_for(std::chrono::milliseconds(10));
    if(!slam.WorkersFinishedForDiagnostics()) {
        std::cerr << "Workers not stopped: skipped final map export; online diagnostics are saved.\n";
        return 0;
    }
    auto maps=slam.GetAtlasForDiagnostics()->GetAllMaps();
    size_t kfs=0;
    std::ofstream pts(out/"map_points.csv"); pts << "map_id,x,y,z\n";
    std::ofstream keyframes(out/"keyframes.csv"); keyframes << "map_id,time_s,x,y,z\n";
    for(auto* m:maps) {
        kfs+=m->GetAllKeyFrames().size();
        for(auto* k:m->GetAllKeyFrames()) if(!k->isBad()) {
            const auto p=k->GetCameraCenter();
            keyframes << m->GetId() << ',' << k->mTimeStamp << ',' << p.x() << ',' << p.y() << ',' << p.z() << '\n';
        }
        for(auto* p:m->GetAllMapPoints()) if(!p->isBad()) {
            const auto v=p->GetWorldPos(); pts << m->GetId() << ',' << v.x() << ',' << v.y() << ',' << v.z() << '\n';
        }
    }
    if(kfs>0) slam.SaveTrajectoryEuRoC((out/"trajectory_largest_map_euroc.txt").string());
    std::cout << "RESULT frames=" << n << " state_OK=" << ok << " maps=" << maps.size() << " keyframes=" << kfs << std::endl;
    return 0;
}
