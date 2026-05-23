/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2024/2/27
 * @Time        : 14:41
 * @Description :
 */
package com.ruoyi.system.service.impl;

import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import com.ruoyi.system.domain.TestInfo;
import com.ruoyi.system.mapper.TestInfoMapper;
import com.ruoyi.system.service.TestInfoService;
import org.springframework.stereotype.Service;

@Service
public class TestInfoServiceImpl extends ServiceImpl<TestInfoMapper, TestInfo> implements TestInfoService {
}
