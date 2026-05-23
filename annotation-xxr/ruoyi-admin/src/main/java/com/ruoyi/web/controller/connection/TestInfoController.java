/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2024/2/27
 * @Time        : 14:42
 * @Description :
 */
package com.ruoyi.web.controller.connection;

import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.ruoyi.common.annotation.Anonymous;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.common.core.domain.model.LoginUser;
import com.ruoyi.system.domain.AnaDataSet;
import com.ruoyi.system.domain.TestInfo;
import com.ruoyi.system.service.TestInfoService;
import com.ruoyi.web.controller.tool.PermissionCheck;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import javax.annotation.Resource;
import javax.servlet.http.HttpServletRequest;

import static com.ruoyi.common.core.domain.AjaxResult.success;

@RestController
@RequestMapping("/testInfo")
public class TestInfoController {

    @Resource
    TestInfoService testInfoService;
    @PermissionCheck
    @GetMapping("/t")
    public AjaxResult getTestInfo() {
        return success(1);
        //http get post put delete
    }

}
