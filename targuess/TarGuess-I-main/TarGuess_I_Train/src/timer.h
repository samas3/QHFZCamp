/*
 * timer.h
 */

#ifndef TIMER_H_
#define TIMER_H_

#include <time.h>
#include <map>
#include <iostream>
#include <thread>
#include <atomic>
#include "person.h"

using namespace std;

class CTimer {
public:
    CTimer();
    ~CTimer();
    /* Print Information */
    static person & pi; // Personal Identifiable Information
    static int &trained_num; // Number of trained passwords
    static int &tot_num; // Total Number
    static time_t start_time;
    static float time_cost;
    static string status;
    /* Print Information */
    
    void StartTimer(float nElapse);
    void EndTimer();
    
    static void ThreadFunc(float* pParam);

private:
    float m_Elapse;
    std::thread* m_hThread;
    std::atomic<bool> m_bStop;
};

#endif /* TIMER_H_ */
