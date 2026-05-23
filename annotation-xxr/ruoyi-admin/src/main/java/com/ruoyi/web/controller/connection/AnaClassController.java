/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/12/21
 * @Time        : 20:49
 * @Description :
 */
package com.ruoyi.web.controller.connection;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.common.core.domain.model.LoginUser;
import com.ruoyi.framework.web.service.TokenService;
import com.ruoyi.system.domain.AnaClass;
import com.ruoyi.system.domain.AnaDataSet;
import com.ruoyi.system.service.AnaClassService;
import com.ruoyi.system.service.AnaDataSetService;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import javax.annotation.Resource;
import javax.servlet.http.HttpServletRequest;
import javax.websocket.server.PathParam;

import static com.ruoyi.common.core.domain.AjaxResult.success;

@RestController
@RequestMapping("/anaClass")
public class AnaClassController {
    /**
     * 服务对象
     */
    @Resource
    private AnaClassService anaClassService;
    @Resource
    private TokenService tokenService;


    @PreAuthorize("@ss.hasPermi('anaClass')")
    @PostMapping("/query")
    public AjaxResult getAnaClass(@RequestBody AnaClass anaClass, HttpServletRequest request) {
        LoginUser loginUser = tokenService.getLoginUser(request);
        anaClass.setUserId(loginUser.getUserId());
        LambdaQueryWrapper<AnaClass> lambdaQueryWrapper = new LambdaQueryWrapper<>();
        if(anaClass.getName()!=null)
            lambdaQueryWrapper.like(AnaClass::getName,anaClass.getName());
        return success(anaClassService.list(lambdaQueryWrapper));
    }
    @PreAuthorize("@ss.hasPermi('anaClass')")
    @GetMapping("/id")
    public AjaxResult getOneAnaClass(@RequestParam Long id, HttpServletRequest request) {
        return success(anaClassService.getById(id));
    }

    @PreAuthorize("@ss.hasPermi('anaClass')")
    @PostMapping()
    public AjaxResult addAnaClass(@RequestBody AnaClass anaClass, HttpServletRequest request) {
        LoginUser loginUser = tokenService.getLoginUser(request);
        anaClass.setUserId(loginUser.getUserId());
        return success(anaClassService.save(anaClass));
    }

    @PreAuthorize("@ss.hasPermi('anaClass')")
    @PutMapping()
    public AjaxResult updateAnaClass(@RequestBody AnaClass anaClass, HttpServletRequest request) {
        LoginUser loginUser = tokenService.getLoginUser(request);
        anaClass.setUserId(loginUser.getUserId());
        return success(anaClassService.updateById(anaClass));
    }

    @PreAuthorize("@ss.hasPermi('anaClass')")
    @DeleteMapping
    public AjaxResult deleteAnaDataSet(@PathParam("id") Long id, HttpServletRequest request) {
        return success(anaClassService.removeById(id));
    }
}
