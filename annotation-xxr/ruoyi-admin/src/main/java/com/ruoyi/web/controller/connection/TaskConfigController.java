/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2024/5/28
 * @Time        : 下午1:44
 * @Description :
 */
package com.ruoyi.web.controller.connection;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.ruoyi.common.core.controller.BaseController;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.common.core.domain.model.LoginUser;
import com.ruoyi.common.core.page.TableDataInfo;
import com.ruoyi.framework.web.service.TokenService;
import com.ruoyi.system.domain.TaskConfig;
import com.ruoyi.system.service.TaskConfigService;
import io.swagger.annotations.Api;
import lombok.extern.slf4j.Slf4j;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import javax.annotation.Resource;
import javax.servlet.http.HttpServletRequest;

@Slf4j
@Api
@RestController
@RequestMapping("/task/configs")
public class TaskConfigController  extends BaseController {
    @Resource
    TaskConfigService taskConfigService;
    @Resource
    private TokenService tokenService;

    @PostMapping
    public AjaxResult addTaskConfig(@RequestBody TaskConfig taskConfig, HttpServletRequest request) {
        log.error(String.valueOf(taskConfig));
        LoginUser user = tokenService.getLoginUser(request);
        taskConfig.setUserId(user.getUserId());
        if( taskConfigService.saveOrUpdate(taskConfig)){
            return AjaxResult.success();
        }else{
            return AjaxResult.error();
        }
    }

    @GetMapping("list")
    public TableDataInfo getTaskConfigs(TaskConfig taskConfig, HttpServletRequest request) {
        LoginUser user = tokenService.getLoginUser(request);

        if(taskConfig.getUserId()==null|| taskConfig.getUserId()!=0){
            taskConfig.setUserId(user.getUserId());
        }
        return getDataTable( taskConfigService.selectAllTaskConfig(taskConfig));
    }
    @GetMapping("/modal")
    @PreAuthorize("@ss.hasPermi('taskConfig')")
    public AjaxResult getTaskConfig(Long id, HttpServletRequest request) {
        LoginUser user = tokenService.getLoginUser(request);

        return success( taskConfigService.getTaskConfigById(id));
    }
    @DeleteMapping
    public AjaxResult deleteTaskConfig(Long id, HttpServletRequest request) {
        LoginUser user = tokenService.getLoginUser(request);

        LambdaQueryWrapper<TaskConfig> queryWrapper = new LambdaQueryWrapper<>();
        queryWrapper.eq(TaskConfig::getId, id);
        queryWrapper.eq(TaskConfig::getUserId, user.getUserId());
        if(taskConfigService.remove(queryWrapper)){
            return AjaxResult.success();
        }else{
            return AjaxResult.error();
        }
    }
}
