/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/11/24
 * @Time        : 14:58
 * @Description :
 */
package com.ruoyi.web.controller.connection;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.ruoyi.common.annotation.Log;
import com.ruoyi.common.core.controller.BaseController;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.common.core.domain.model.LoginUser;
import com.ruoyi.common.core.page.TableDataInfo;
import com.ruoyi.common.enums.BusinessType;
import com.ruoyi.framework.web.service.TokenService;
import com.ruoyi.system.domain.AnaPatient;
import com.ruoyi.system.domain.AnaTask;
import com.ruoyi.system.service.IAnaTaskService;
import com.ruoyi.web.controller.tool.PermissionCheck;
import io.swagger.annotations.Api;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import javax.servlet.http.HttpServletRequest;
import javax.websocket.server.PathParam;
import java.util.List;

import static com.ruoyi.common.core.domain.AjaxResult.success;
import static com.ruoyi.common.utils.PageUtils.startPage;

@Api
@RestController
@RequestMapping("/tasks")
public class AnaTaskController extends BaseController {

    @Autowired
    IAnaTaskService anaTaskService;
    @Autowired
    private TokenService tokenService;

    @PreAuthorize("@ss.hasPermi('task:task:id')")
    @GetMapping()
    public AjaxResult getById(HttpServletRequest request, @PathParam("id") Long id) {
        return success(anaTaskService.selectAnaPatientById(id));
    }

//    public void test(){
//        LambdaQueryWrapper<AnaTask> lambdaQueryWrapper = new LambdaQueryWrapper<>();
//        // 查询更新时间小于某个时间阈值，并且状态不是100（已完成）的任务
//        lambdaQueryWrapper.lt(AnaTask::getUpdateTime,lastTime);
//        lambdaQueryWrapper.ne(AnaTask::getState,100);
//        List<AnaTask> anaTasks = anaTaskService.list(lambdaQueryWrapper);
//        // 把anaTasks的state全部设置为-1
//
//
//        //更新数据库
//        anaTaskService.saveOrUpdateBatch(anaTasks);
//
//    }

    @PreAuthorize("@ss.hasPermi('task:task:edit')")
    @PutMapping
    public AjaxResult edit(@RequestBody AnaTask anaTask) {
        return toAjax(anaTaskService.updateAnaTask(anaTask));
    }

    @PermissionCheck
    @PutMapping("api")
    public AjaxResult editByServer(@RequestBody AnaTask anaTask) {

        return toAjax(anaTaskService.updateAnaTask(anaTask));
    }

    @PermissionCheck
    @GetMapping("api/id")
    public AjaxResult getByServer(@RequestParam Long id) {
        return success(anaTaskService.getById(id));
    }

    @PreAuthorize("@ss.hasPermi('task:task:id')")
    @DeleteMapping()
    public AjaxResult deleteById(@RequestParam Long id) {
        return toAjax(anaTaskService.removeById(id));
    }


    @PreAuthorize("@ss.hasPermi('task:task:list')")
    @GetMapping("/list")
    public TableDataInfo list(AnaTask anaTask, HttpServletRequest request) {
        LoginUser user = tokenService.getLoginUser(request);
        anaTask.setUserId(user.getUserId());
        startPage();
        List<AnaTask> list = anaTaskService.selectAnaTaskList(anaTask);
        return getDataTable(list);
    }
    @PreAuthorize("@ss.hasPermi('task:task:list')")
    @GetMapping("/listResult")
    public AjaxResult listResult(@RequestParam List<Long> ids, HttpServletRequest request) {
        List<AnaTask> list = anaTaskService.listByIds(ids);
        return success(list);
    }

    @PreAuthorize("@ss.hasPermi('task')")
    @PostMapping
    public AjaxResult insertTask(@RequestBody AnaTask anaTask, HttpServletRequest request) {
        LoginUser user = tokenService.getLoginUser(request);
        anaTask.setUserId(user.getUserId());
        return success(anaTaskService.createTask(anaTask));
    }
}
