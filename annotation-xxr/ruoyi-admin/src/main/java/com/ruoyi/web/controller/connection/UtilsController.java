/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/12/18
 * @Time        : 16:11
 * @Description :
 */
package com.ruoyi.web.controller.connection;

import com.ruoyi.common.core.controller.BaseController;
import com.ruoyi.common.core.domain.AjaxResult;
import io.swagger.annotations.Api;
import lombok.extern.slf4j.Slf4j;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@Slf4j
@Api
@RestController
@RequestMapping("/utils")
public class UtilsController extends BaseController {
    @PreAuthorize("@ss.hasPermi('*')")
    @RequestMapping("auth")
    public AjaxResult auth(){
        return success(true);
    }
}
