#include "gx/hud_meter.h"
#include <cassert>
#include <cmath>
#include <iostream>
using gx::hud::MeterRect;using gx::hud::MeterTracker;
MeterRect green(float a,float b){return {a,b,.76f,.82f,0,255,0,255};}
MeterRect red(float a,float b){return {a,b,.76f,.82f,255,0,0,255};}
void near(std::optional<float> v,float want){assert(v&&std::fabs(*v-want)<.0001f);}
int main(){
 MeterTracker meter;near(meter.measure(std::vector<MeterRect>{green(0,1)},1),1);
 near(meter.measure(std::vector<MeterRect>{green(0,.6f),red(.6f,1)},2),.6f);
 near(meter.measure(std::vector<MeterRect>{green(0,1),red(.25f,1)},3),.25f);
 near(meter.measure(std::vector<MeterRect>{red(0,1),green(0,.4f)},4),.4f);
 near(meter.measure(std::vector<MeterRect>{green(0,1),green(0,1),red(.3f,1),red(.3f,1)},5),.3f);
 near(meter.measure(std::vector<MeterRect>{red(0,1)},6),0);
 near(meter.measure(std::vector<MeterRect>{green(0,1)},7),1);
 near(meter.measure(std::vector<MeterRect>{green(0,.5f)},8),.5f);
 near(meter.measure(std::vector<MeterRect>{green(0,.4f)},200),1);
 MeterTracker trail;auto yellow=red(.2f,.4f);yellow.r=255;yellow.g=255;yellow.b=54;near(trail.measure(std::vector<MeterRect>{green(0,.2f),yellow,red(.4f,1)},1),.2f);
 auto invisible=green(0,1);invisible.a=0;assert(!meter.measure(std::vector<MeterRect>{invisible},201));
 auto border=green(-.1f,1.1f);border.r=border.g=border.b=80;
 MeterTracker first_partial;near(first_partial.measure(std::vector<MeterRect>{border,red(0,1),green(0,.2f)},1),.2f);
 std::cout<<"PASS: split fills, batched backgrounds, painter order, duplicate triangles, empty/refilled meters, lone fill tracking, absence reset and transparent/border rejection\n";
}
