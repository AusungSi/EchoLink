/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/12/8
 * @Time        : 20:16
 * @Description :
 */
package com.ruoyi.web.controller.connection;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.common.core.domain.model.LoginUser;
import com.ruoyi.framework.web.service.TokenService;
import com.ruoyi.system.domain.AnaFormConfig;
import com.ruoyi.system.domain.TaskConfig;
import com.ruoyi.system.service.AnaFormConfigService;
import com.ruoyi.system.service.TaskConfigService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import javax.annotation.Resource;
import javax.servlet.http.HttpServletRequest;

import java.util.List;

import static com.ruoyi.common.core.domain.AjaxResult.error;
import static com.ruoyi.common.core.domain.AjaxResult.success;

@RestController
@RequestMapping("anaFormConfig")
public class AnaFormConfigController {
    @Autowired
    AnaFormConfigService anaFormConfigService;
    @Autowired
    private TokenService tokenService;

    @Resource
    TaskConfigService taskConfigService;

    @PreAuthorize("@ss.hasPermi('anaFormConfig')")
    @PostMapping("/query")
    public AjaxResult getAnaFormConfigs(@RequestBody AnaFormConfig anaFormConfig, HttpServletRequest request) {
        LoginUser loginUser = tokenService.getLoginUser(request);
        anaFormConfig.setUserId(loginUser.getUserId());
        return success(anaFormConfigService.getAnaFormConfig(anaFormConfig));
    }

    @PreAuthorize("@ss.hasPermi('anaFormConfig')")
    @GetMapping("/id")
    public AjaxResult getAnaFormConfig(@RequestParam Long id) {
        return success(anaFormConfigService.getById(id));
    }

    @PreAuthorize("@ss.hasPermi('anaFormConfig')")
    @PostMapping()
    public AjaxResult insertAnaFormConfig(@RequestBody AnaFormConfig anaFormConfig, HttpServletRequest request){
        LoginUser loginUser = tokenService.getLoginUser(request);
        anaFormConfig.setUserId(loginUser.getUserId());
        anaFormConfigService.addAnaFormConfig(anaFormConfig);
        return success(anaFormConfigService.getAnaFormConfigById(anaFormConfig.getId()));
    }

    @PreAuthorize("@ss.hasPermi('anaFormConfig')")
    @PutMapping()
    public AjaxResult updateAnaFormConfig(@RequestBody AnaFormConfig anaFormConfig, HttpServletRequest request){
        LoginUser loginUser = tokenService.getLoginUser(request);
        anaFormConfig.setUserId(loginUser.getUserId());
        return success(anaFormConfigService.updateAnaFormConfig(anaFormConfig));
    }
    @PreAuthorize("@ss.hasPermi('anaFormConfig')")
    @DeleteMapping("/{id}")
    public AjaxResult deleteAnaFormConfig(@PathVariable Long id, HttpServletRequest request){
        LambdaQueryWrapper<TaskConfig> lambdaQueryWrapper = new LambdaQueryWrapper<>();

        lambdaQueryWrapper.apply("JSON_SEARCH(marked_form_configs_json, 'one', '"+id+"', NULL, '$**.markedFormConfigId') IS NOT NULL");
        List<TaskConfig> taskConfigList = taskConfigService.list(lambdaQueryWrapper);
        if(!taskConfigList.isEmpty()){
            return AjaxResult.warn("该表单配置被任务："+taskConfigList.get(0).getName()+"使用，无法删除");
        }
        LoginUser loginUser = tokenService.getLoginUser(request);
        LambdaQueryWrapper<AnaFormConfig> anaFormConfigLambdaQueryWrapper = new LambdaQueryWrapper<>();
        anaFormConfigLambdaQueryWrapper.eq(AnaFormConfig::getUserId,loginUser.getUserId());
        anaFormConfigLambdaQueryWrapper.eq(AnaFormConfig::getId,id);
        if(anaFormConfigService.remove(anaFormConfigLambdaQueryWrapper)){
            return success(anaFormConfigService.deleteAnaFormConfigId(id));

        }
        else{
            return error("权限不足！");

        }

    }
}
